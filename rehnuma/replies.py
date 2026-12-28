"""What the engine sends back. whatsapp.py turns these into Cloud API messages; simulate.py prints them."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Text:
    body: str


@dataclass
class Options:
    """Up to 3 options become WhatsApp reply buttons; 4 to 10 become a list. She can also reply with the number."""
    body: str
    options: list[tuple[str, str]] = field(default_factory=list)  # (id, title)
    button: str = "Menu"


@dataclass
class Image:
    """A picture card or product photo served from /static."""
    path: str      # e.g. "cards/swell.png"
    caption: str = ""


@dataclass
class Inbound:
    text: str = ""
    choice: str | None = None   # id of the tapped button or list row
    kind: str = "text"          # text | choice | voice | voice_failed | unsupported
    ai_sign: str | None = None  # a danger sign the AI safety check found when the rules found none (see Engine.handle)


@dataclass
class AIAnswer:
    """A short AI reply to a question the knowledge base does not answer outright. Engine.handle() turns it into
    Text after the engine lock is released (or into `fallback` when AI is off or fails). `prompt` already holds
    the vetted answers the reply may use, so the AI never answers health questions from its own knowledge."""
    prompt: str
    fallback: list = field(default_factory=list)
    label: str = ""
    system: str = ""                                  # the rules and vetted answers (system prompt)
    off_topic: list = field(default_factory=list)     # sent when the AI says the message is not about health
