"""Meta WhatsApp Cloud API: check signatures, read incoming messages, send replies, download voice notes."""
from __future__ import annotations

import hashlib
import hmac
import logging
from dataclasses import dataclass

import httpx

from .config import Settings
from .replies import Image, Options, Text

log = logging.getLogger("rehnuma.whatsapp")


def verify_signature(app_secret: str, body: bytes, header: str | None) -> bool:
    if not app_secret or not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header[7:])


@dataclass
class Incoming:
    phone: str
    msg_id: str
    kind: str              # text | choice | audio | unsupported
    text: str = ""
    choice: str | None = None
    media_id: str | None = None


def parse_webhook(payload: dict) -> list[Incoming]:
    out: list[Incoming] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for m in (change.get("value") or {}).get("messages", []) or []:
                phone, mid, typ = m.get("from", ""), m.get("id", ""), m.get("type")
                if typ == "text":
                    out.append(Incoming(phone, mid, "text", text=(m.get("text") or {}).get("body", "")))
                elif typ == "interactive":
                    it = m.get("interactive") or {}
                    reply = it.get("button_reply") or it.get("list_reply") or {}
                    out.append(Incoming(phone, mid, "choice", text=reply.get("title", ""), choice=reply.get("id")))
                elif typ == "button":  # quick reply on a template
                    b = m.get("button") or {}
                    out.append(Incoming(phone, mid, "text", text=b.get("text", "")))
                elif typ == "reaction":
                    continue  # a 👍 on one of our messages needs no answer
                elif typ == "request_welcome":  # she opened the chat for the first time
                    out.append(Incoming(phone, mid, "text", text="salam"))
                elif typ in ("audio", "voice"):
                    out.append(Incoming(phone, mid, "audio", media_id=(m.get(typ) or {}).get("id")))
                else:
                    out.append(Incoming(phone, mid, "unsupported"))
    return out


def failed_sends(payload: dict) -> list[str]:
    """Meta reports some send errors later, as a 'failed' status (for example a picture it could not download, or a
    number outside the test number's allowed list). Returns one readable line per failure, without the phone number."""
    out: list[str] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for st in (change.get("value") or {}).get("statuses", []) or []:
                if st.get("status") != "failed":
                    continue
                for err in st.get("errors") or [{}]:
                    detail = ((err.get("error_data") or {}).get("details") or err.get("message") or "")[:300]
                    out.append(f"{err.get('code', '?')} {err.get('title', '')}: {detail}".strip())
    return out


def _row(i: str, title: str) -> dict:
    """WhatsApp list rows: title up to 24 characters, description up to 72. A longer question keeps its full words
    in the description instead of being cut off."""
    if len(title) <= 24:
        return {"id": i[:200], "title": title}
    return {"id": i[:200], "title": title[:23].rstrip() + "…", "description": title[:72]}


def to_payload(to: str, reply, public_url: str = "") -> dict:
    base = {"messaging_product": "whatsapp", "recipient_type": "individual", "to": to}
    if isinstance(reply, Text):
        return {**base, "type": "text", "text": {"body": reply.body[:4096], "preview_url": False}}
    if isinstance(reply, Image):
        if not public_url:
            return {**base, "type": "text", "text": {"body": reply.caption[:4096] or "🖼"}}
        return {**base, "type": "image", "image": {"link": f"{public_url}/static/{reply.path}", "caption": reply.caption[:1024]}}
    if isinstance(reply, Options):
        opts = reply.options[:10]
        if len(opts) <= 3:
            action = {"buttons": [{"type": "reply", "reply": {"id": i[:256], "title": title if len(title) <= 20 else title[:19].rstrip() + "…"}} for i, title in opts]}
            kind = "button"
        else:
            action = {"button": (reply.button or "Menu")[:20],
                      "sections": [{"title": "Rehnuma", "rows": [_row(i, title) for i, title in opts]}]}
            kind = "list"
        return {**base, "type": "interactive",
                "interactive": {"type": kind, "body": {"text": reply.body[:1024]}, "action": action}}
    raise TypeError(f"Unknown reply {reply!r}")


class WhatsApp:
    def __init__(self, s: Settings, client: httpx.Client | None = None):
        self.s = s
        self.http = client or httpx.Client(timeout=20)
        self.base = f"https://graph.facebook.com/{s.graph_version}"

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.s.whatsapp_token}"}

    def send(self, to: str, reply) -> bool:
        payload = to_payload(to, reply, self.s.public_url)
        if isinstance(reply, Options) and len(reply.body) > 1024:  # long text goes first, buttons after
            self.send(to, Text(reply.body))
            payload["interactive"]["body"]["text"] = "👇"
        try:
            r = self.http.post(f"{self.base}/{self.s.phone_number_id}/messages", json=payload, headers=self._headers())
            if r.status_code >= 300:
                log.error("send failed: %s %s", r.status_code, r.text[:500])
                return False
            return True
        except httpx.HTTPError as e:
            log.error("send failed: %s", e)
            return False

    def download_media(self, media_id: str) -> bytes | None:
        """The voice note's bytes, or None if it cannot be fetched or is bigger than REHNUMA_VOICE_MAX_MB."""
        limit = int(self.s.voice_max_mb * 1024 * 1024)
        try:
            meta = self.http.get(f"{self.base}/{media_id}", headers=self._headers())
            meta.raise_for_status()
            info = meta.json()
            if int(info.get("file_size") or 0) > limit:
                log.warning("voice note skipped: %s bytes is over the limit", info.get("file_size"))
                return None
            chunks, size = [], 0
            with self.http.stream("GET", info["url"], headers=self._headers()) as data:
                data.raise_for_status()
                for chunk in data.iter_bytes():
                    size += len(chunk)
                    if size > limit:
                        log.warning("voice note skipped: over the size limit while downloading")
                        return None
                    chunks.append(chunk)
            return b"".join(chunks)
        except (httpx.HTTPError, KeyError, ValueError) as e:
            log.error("media download failed: %s", e)
            return None
