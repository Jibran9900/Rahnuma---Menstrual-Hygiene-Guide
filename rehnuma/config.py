"""All settings come from environment variables, so the code never needs editing."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
ROOT_DIR = PKG_DIR.parent
DEV_SALT = "rehnuma-local-development-salt-do-not-use-in-production"


def _flag(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _int(value: str | None, default: int) -> int:
    try:
        return int(str(value).strip()) if value is not None and str(value).strip() else default
    except ValueError:
        return default


def parse_agent_codes(raw: str) -> dict[str, str]:
    """'4821:Hyderabad,5532:Karachi' -> {'4821': 'Hyderabad', '5532': 'Karachi'}"""
    codes: dict[str, str] = {}
    for part in (raw or "").split(","):
        if ":" in part:
            code, district = part.split(":", 1)
            if code.strip():
                codes[code.strip().upper()] = district.strip() or "Unknown"
    return codes


# Checked 2026-12-06 against findahelpline.com (Rozan: emotional health, self-harm, violence against women) and the
# Ministry of Human Rights site (1099: free, nationwide). Re-check before launch; set the variable to "" to hide.
DEFAULT_HELPLINE = "Rozan 0304-111-1741"
DEFAULT_VIOLENCE_HELPLINE = "Insani Huqooq 1099 (muft) · Police 15"


@dataclass
class Settings:
    whatsapp_token: str = ""
    phone_number_id: str = ""
    app_secret: str = ""
    verify_token: str = ""
    graph_version: str = "v21.0"
    salt: str = ""
    db_path: str = "rehnuma.db"
    approved_only: bool = True
    allow_unreviewed: bool = False
    db_key: str = ""
    allow_plain_db: bool = False
    retention_days: int = 365
    rate_per_minute: int = 15
    rate_per_day: int = 200
    voice_max_mb: float = 5.0
    alert_url: str = ""
    whisper_model: str = "small"
    voice_lang: str = "ur"
    public_url: str = ""
    wallet: str = "demo"
    agent_codes: dict[str, str] = field(default_factory=dict)
    helpline: str = DEFAULT_HELPLINE   # mental health helpline, shown with the self-harm, low mood and mood check messages
    violence_helpline: str = DEFAULT_VIOLENCE_HELPLINE  # shown with the violence message
    bot_number: str = ""      # Rehnuma's WhatsApp number (digits), for "share with your daughter" links
    ai_key: str = ""          # Anthropic API key: turns on short AI replies to questions the fixed answers miss
    ai_model: str = "claude-opus-5-5"
    kb_path: str = str(ROOT_DIR / "kb" / "knowledge_base.json")
    products_path: str = str(ROOT_DIR / "kb" / "products.json")
    costs_path: str = str(ROOT_DIR / "kb" / "delivery_costs.json")
    admin_token: str = ""     # password for the company dashboard at /admin (off when empty)
    dev: bool = False

    @classmethod
    def from_env(cls, env: dict | None = None) -> "Settings":
        e = os.environ if env is None else env
        s = cls(
            whatsapp_token=e.get("WHATSAPP_TOKEN", ""),
            phone_number_id=e.get("WHATSAPP_PHONE_NUMBER_ID", ""),
            app_secret=e.get("WHATSAPP_APP_SECRET", ""),
            verify_token=e.get("WHATSAPP_VERIFY_TOKEN", ""),
            graph_version=e.get("GRAPH_API_VERSION", "v21.0") or "v21.0",
            salt=e.get("REHNUMA_SALT", ""),
            db_path=e.get("REHNUMA_DB", "rehnuma.db") or "rehnuma.db",
            # Doctor approved answers only, unless switched off on purpose (REHNUMA_DEV, or REHNUMA_ALLOW_UNREVIEWED).
            approved_only=(not _flag(e.get("REHNUMA_DEV"))) if not (e.get("REHNUMA_APPROVED_ONLY") or "").strip()
            else _flag(e.get("REHNUMA_APPROVED_ONLY")),
            allow_unreviewed=_flag(e.get("REHNUMA_ALLOW_UNREVIEWED")),
            db_key=e.get("REHNUMA_DB_KEY", "") or "",
            allow_plain_db=_flag(e.get("REHNUMA_ALLOW_PLAIN_DB")),
            retention_days=_int(e.get("REHNUMA_RETENTION_DAYS"), 365),
            rate_per_minute=_int(e.get("REHNUMA_RATE_PER_MINUTE"), 15),
            rate_per_day=_int(e.get("REHNUMA_RATE_PER_DAY"), 200),
            voice_max_mb=float(_int(e.get("REHNUMA_VOICE_MAX_MB"), 5)),
            alert_url=(e.get("REHNUMA_ALERT_URL", "") or "").strip(),
            whisper_model=e.get("REHNUMA_WHISPER_MODEL", "small") or "small",
            voice_lang=e.get("REHNUMA_VOICE_LANG", "ur") or "ur",
            public_url=(e.get("REHNUMA_PUBLIC_URL", "") or "").rstrip("/"),
            wallet=(e.get("REHNUMA_WALLET", "demo") or "demo").lower(),
            agent_codes=parse_agent_codes(e.get("REHNUMA_AGENT_CODES", "")),
            helpline=(e.get("REHNUMA_HELPLINE", DEFAULT_HELPLINE) or "").strip()[:80],
            violence_helpline=(e.get("REHNUMA_VIOLENCE_HELPLINE", DEFAULT_VIOLENCE_HELPLINE) or "").strip()[:80],
            bot_number="".join(ch for ch in (e.get("REHNUMA_BOT_NUMBER", "") or "") if ch.isdigit())[:15],
            ai_key=(e.get("REHNUMA_AI_KEY", "") or "").strip(),
            ai_model=(e.get("REHNUMA_AI_MODEL", "") or "").strip() or "claude-opus-5-5",
            admin_token=(e.get("REHNUMA_ADMIN_TOKEN", "") or "").strip(),
            dev=_flag(e.get("REHNUMA_DEV")),
        )
        for key, attr in (("REHNUMA_KB", "kb_path"), ("REHNUMA_PRODUCTS", "products_path"), ("REHNUMA_COSTS", "costs_path")):
            if e.get(key):
                setattr(s, attr, e[key])
        if not s.salt and s.dev:
            s.salt = DEV_SALT
        return s

    def problems(self) -> list[str]:
        """Settings that stop the server from running safely."""
        p = []
        if not self.salt:
            p.append("REHNUMA_SALT is not set (use 40 or more random characters and never change it)")
        elif len(self.salt) < 40 and not self.dev:
            p.append("REHNUMA_SALT is shorter than 40 characters")
        if not self.dev and not self.approved_only and not self.allow_unreviewed:
            p.append("REHNUMA_APPROVED_ONLY=0 sends answers the doctor has not approved; set REHNUMA_ALLOW_UNREVIEWED=1 "
                     "as well, on a test server only")
        if not self.dev and not self.allow_plain_db and len(self.db_key) < 32:
            p.append("REHNUMA_DB_KEY is not set or shorter than 32 characters: it encrypts the database (set it once and "
                     "keep it safe; without it the data cannot be read)")
        if self.admin_token and len(self.admin_token) < 24 and not self.dev:
            p.append("REHNUMA_ADMIN_TOKEN is shorter than 24 characters: it guards the dashboard, use a long random one")
        if not self.dev:
            short = [c for c in self.agent_codes if len(c) < 8]
            if short:
                p.append("REHNUMA_AGENT_CODES has codes shorter than 8 characters (" + ", ".join(sorted(short)) +
                         "): use long random codes so they cannot be guessed")
            for name, value in (("WHATSAPP_TOKEN", self.whatsapp_token), ("WHATSAPP_PHONE_NUMBER_ID", self.phone_number_id),
                                ("WHATSAPP_APP_SECRET", self.app_secret), ("WHATSAPP_VERIFY_TOKEN", self.verify_token)):
                if not value:
                    p.append(f"{name} is not set")
        return p
