"""Web server for Meta's webhook. Start with: uvicorn rehnuma.app:app --host 0.0.0.0 --port $PORT"""
from __future__ import annotations

import base64
import hmac
import json
import logging
import threading
import time
from collections import defaultdict, deque
from dataclasses import asdict
from typing import Callable

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, dashboard, voice
from .ai import AI
from .alerts import Alerter
from .config import PKG_DIR, Settings
from .db import DB
from .engine import Engine
from .kb import KB
from .replies import Inbound
from .wallet import make_wallet
from .whatsapp import Incoming, WhatsApp, failed_sends, parse_webhook, verify_signature

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("rehnuma")

RETRY_EVERY_S = 60        # look for messages left unanswered by a crash or restart
STUCK_AFTER_S = 300       # /health reports a problem if a message has waited longer than this
PURGE_EVERY_S = 86400     # automatic deletion runs once a day


def create_app(settings: Settings | None = None, sender=None,
               transcriber: Callable[[bytes, str, str], str | None] | None = None,
               alerter: Alerter | None = None, background_worker: bool = True) -> FastAPI:
    s = settings or Settings.from_env()
    problems = s.problems()
    if problems:
        raise RuntimeError("Rehnuma cannot start: " + "; ".join(problems))
    db = DB(s.db_path, s.db_key)
    kb = KB.load(s.kb_path, s.approved_only)
    engine = Engine(s, db, kb, make_wallet(s.wallet, db), ai=AI(s.ai_key, s.ai_model))
    wa = sender or WhatsApp(s)
    stt = transcriber or voice.transcribe
    alerts = alerter or Alerter(s.alert_url)
    counts = kb.counts()
    erased = db.purge(s.retention_days)
    log.info("Rehnuma %s ready: %s entries, %s approved, approved only=%s, wallet=%s, voice=%s, encrypted=%s, "
             "erased %s inactive", __version__, counts["entries"], counts["approved"], s.approved_only, s.wallet,
             voice.available(), db.encrypted, erased)
    if s.approved_only and counts["urgent_approved"] < counts["urgent"]:
        log.warning("%s danger messages are not approved yet; the minimal fallback message will be sent for those",
                    counts["urgent"] - counts["urgent_approved"])

    app = FastAPI(title="Rehnuma", version=__version__, docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=str(PKG_DIR / "static")), name="static")
    app.state.engine, app.state.db, app.state.alerts = engine, db, alerts
    stats = {"handled": 0, "failed": 0, "send_failed": 0, "last_purge": time.time()}

    @app.get("/health")
    def health():
        db_ok = db.ping()
        waiting = db.inbox_oldest_age() if db_ok else 0
        ok = db_ok and waiting < STUCK_AFTER_S
        body = {"ok": ok, "version": __version__, "db": db_ok, "encrypted": db.encrypted, "oldest_waiting_s": waiting,
                "approved_only": s.approved_only, "voice": voice.available(),
                **{k: v for k, v in stats.items() if k != "last_purge"}, **counts}
        if not ok:
            alerts.alert("health check failing", "database down" if not db_ok else f"message waiting {waiting}s")
        return JSONResponse(body, status_code=200 if ok else 503)

    @app.get("/webhook")
    def verify(request: Request):
        q = request.query_params
        if q.get("hub.mode") == "subscribe" and s.verify_token and q.get("hub.verify_token") == s.verify_token:
            return PlainTextResponse(q.get("hub.challenge", ""))
        raise HTTPException(status_code=403, detail="verify token mismatch")

    @app.post("/webhook")
    async def receive(request: Request, background: BackgroundTasks):
        raw = await request.body()
        if not verify_signature(s.app_secret, raw, request.headers.get("x-hub-signature-256")):
            log.warning("rejected webhook with a bad signature (check WHATSAPP_APP_SECRET)")
            raise HTTPException(status_code=401, detail="bad signature")
        try:
            payload = json.loads(raw or b"{}")
        except ValueError:
            raise HTTPException(status_code=400, detail="bad json")
        for problem in failed_sends(payload):
            stats["send_failed"] += 1
            log.error("WhatsApp could not deliver a reply: %s", problem)
            alerts.alert("WhatsApp could not deliver a reply", problem[:200])
        for m in parse_webhook(payload):
            body = asdict(m)
            if db.enqueue(m.msg_id, body):   # saved before Meta gets its 200, so a crash cannot lose it
                background.add_task(process, body)
        return {"ok": True}

    def process(body: dict) -> None:
        mid = body.pop("_inbox", body.get("msg_id"))
        m = Incoming(**{k: v for k, v in body.items() if k in Incoming.__dataclass_fields__})
        try:
            if m.kind == "audio":
                data = wa.download_media(m.media_id) if m.media_id else None
                lang = engine.lang_of(m.phone)
                text = stt(data, "sd" if lang == "sd" else s.voice_lang, s.whisper_model) if data else None
                inbound = Inbound(text=text, kind="voice") if text else Inbound(kind="voice_failed")
            elif m.kind == "choice":
                inbound = Inbound(text=m.text, choice=m.choice, kind="choice")
            elif m.kind == "unsupported":
                inbound = Inbound(kind="unsupported")
            else:
                inbound = Inbound(text=m.text)
            for reply in engine.handle(m.phone, inbound):
                if wa.send(m.phone, reply) is False:
                    stats["send_failed"] += 1
                    alerts.alert("WhatsApp send failed", "check WHATSAPP_TOKEN and the Meta app")
            db.inbox_done(mid)
            stats["handled"] += 1
        except Exception:
            log.exception("failed to handle a message")
            stats["failed"] += 1
            gave_up = db.inbox_failed(mid)
            alerts.alert("message failed" + (" 3 times and was dropped" if gave_up else ", will retry"))

    def retry_waiting() -> int:
        """Answer messages a crash or restart left behind. Returns how many were tried."""
        waiting = db.inbox_waiting(RETRY_EVERY_S)
        for body in waiting:
            process(body)
        if time.time() - stats["last_purge"] > PURGE_EVERY_S:
            stats["last_purge"] = time.time()
            db.purge(s.retention_days)
        return len(waiting)

    app.state.retry_waiting = retry_waiting

    # Company dashboard: /admin, user name "admin", password REHNUMA_ADMIN_TOKEN. Off (404) without a token.
    admin_dir = PKG_DIR / "admin"
    labels = {e.id: e.label("en") for e in kb.entries}
    failures: dict[str, deque] = defaultdict(deque)
    no_store = {"Cache-Control": "no-store", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                                           "script-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"}

    def admin_ok(request: Request) -> None:
        if not s.admin_token:
            raise HTTPException(status_code=404)
        ip = request.client.host if request.client else "?"
        now = time.time()
        if len(failures) > 1000:  # forget old addresses
            for k in [k for k, v in failures.items() if not v or now - v[-1] > 900]:
                del failures[k]
        q = failures[ip]
        while q and now - q[0] > 900:
            q.popleft()
        if len(q) >= 10:
            raise HTTPException(status_code=429, detail="too many wrong passwords, wait 15 minutes")
        auth = request.headers.get("authorization", "")
        given = ""
        if auth.lower().startswith("basic "):
            try:
                given = base64.b64decode(auth[6:]).decode("utf-8", "replace").partition(":")[2]
            except ValueError:
                given = ""
        if not hmac.compare_digest(given.encode(), s.admin_token.encode()):
            if given:
                q.append(now)
                log.warning("wrong dashboard password from %s", ip)
            raise HTTPException(status_code=401, headers={"WWW-Authenticate": 'Basic realm="Rehnuma dashboard"'})

    @app.get("/admin")
    def admin_page(request: Request):
        admin_ok(request)
        return HTMLResponse((admin_dir / "index.html").read_text(encoding="utf-8"), headers=no_store)

    @app.get("/admin/map.json")
    def admin_map(request: Request):
        admin_ok(request)
        return FileResponse(admin_dir / "map.json", media_type="application/json",
                            headers={"Cache-Control": "private, max-age=86400"})

    @app.get("/admin/api/data")
    def admin_data(request: Request):
        admin_ok(request)
        return JSONResponse(dashboard.data(db, labels=labels), headers=no_store)

    @app.get("/admin/api/users.csv")
    def admin_users_csv(request: Request):
        admin_ok(request)
        return Response(dashboard.users_csv(db), media_type="text/csv",
                        headers={**no_store, "Content-Disposition": 'attachment; filename="rehnuma-users.csv"'})

    if background_worker:
        def loop():
            while True:
                time.sleep(RETRY_EVERY_S)
                try:
                    retry_waiting()
                except Exception:
                    log.exception("retry loop failed")
        threading.Thread(target=loop, name="rehnuma-retry", daemon=True).start()

    return app


_app = None


def __getattr__(name: str):  # lets `uvicorn rehnuma.app:app` build the app only when it is asked for
    global _app
    if name == "app":
        if _app is None:
            _app = create_app()
        return _app
    raise AttributeError(name)
