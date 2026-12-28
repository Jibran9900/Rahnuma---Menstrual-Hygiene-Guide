"""Voice notes, transcribed on the server with the open source Whisper model (faster-whisper).
Recordings never leave the server. If faster-whisper is not installed, voice notes get a polite
request to type instead (see Step 5 of the Installation Guide)."""
from __future__ import annotations

import logging
import tempfile
import threading

log = logging.getLogger("rehnuma.voice")
_model = None
_lock = threading.Lock()


def available() -> bool:
    try:
        import faster_whisper  # noqa: F401
        return True
    except ImportError:
        return False


def transcribe(data: bytes, lang: str = "ur", model_name: str = "small") -> str | None:
    global _model
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    try:
        with _lock:
            if _model is None:
                log.info("loading Whisper model %s (first voice note takes up to a minute)", model_name)
                _model = WhisperModel(model_name, device="cpu", compute_type="int8")
        with tempfile.NamedTemporaryFile(suffix=".ogg") as f:
            f.write(data)
            f.flush()
            segments, _info = _model.transcribe(f.name, language=lang, vad_filter=True)
            text = " ".join(s.text.strip() for s in segments).strip()
        return text or None
    except Exception as e:  # a bad recording must never crash the server
        log.error("transcription failed: %s", e)
        return None
