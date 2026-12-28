"""Detect whether a message is Urdu script, Roman Urdu or English."""
import re

URDU_CHARS = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
LATIN_CHARS = re.compile(r"[A-Za-z]")

# Common Roman Urdu function words. Kept short and unambiguous so English is not misread.
ROMAN_URDU_MARKERS = {
    "hai", "hain", "kya", "kyun", "kyon", "kaise", "kab", "kahan", "mein", "mujhe", "meri", "mera",
    "nahi", "nahin", "aur", "ko", "se", "ki", "ka", "ke", "ho", "raha", "rahi", "karein", "karun",
    "chahiye", "sakte", "sakti", "aata", "aati", "hota", "hoti", "bohat", "bahut", "zyada", "kam",
    "khoon", "dard", "pait", "mahwari", "haan", "ji", "theek", "batao", "batayein", "kitne", "kitna",
    "baad", "pehle", "abhi", "agla", "agli", "shuru", "aaj", "kal", "beti", "ammi", "salam", "assalam",
}


def detect_language(text: str, default: str = "ru") -> str:
    """Return 'ur' (Urdu script), 'ru' (Roman Urdu) or 'en' (English)."""
    if not text or not text.strip():
        return default
    urdu = len(URDU_CHARS.findall(text))
    latin = len(LATIN_CHARS.findall(text))
    if urdu and urdu >= latin * 0.5:
        return "ur"
    words = re.findall(r"[a-z']+", text.lower())
    if not words:
        return default
    hits = sum(1 for w in words if w in ROMAN_URDU_MARKERS)
    if hits >= 1 and hits / len(words) >= 0.15:
        return "ru"
    return "en"
