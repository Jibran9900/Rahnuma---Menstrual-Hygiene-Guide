"""Language detection and text clean up for Urdu, Roman Urdu, Sindhi and English."""
from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta

LANGS = ("ro", "ur", "sd", "en")
LANG_NAMES = {"ro": "Roman Urdu", "ur": "اردو", "sd": "سنڌي", "en": "English"}

ARABIC = re.compile(r"[؀-ۿݐ-ݿ]")
LATIN = re.compile(r"[A-Za-z]")
SINDHI_LETTERS = set("ڄڃڇڏڊڌڍٻٽٺڀڻڱڪڦڙ")
SINDHI_WORDS = {"آهي", "آهن", "توهان", "مونکي", "مون", "ڇا", "ٿي", "ٿو", "۾", "جو", "جي", "سان", "ڪيئن", "هجي"}

ROMAN_MARKERS = {
    "hai", "hain", "mein", "mujhe", "mera", "meri", "mere", "kya", "kyun", "nahi", "aur", "ka", "ki", "ke", "ko", "se",
    "hoon", "hun", "raha", "rahi", "rahe", "tha", "thi", "kaise", "kab", "kitne", "kitna", "theek", "acha", "achha",
    "bohat", "bahut", "zyada", "ho", "gaya", "gayi", "karna", "karein", "chahiye", "dard", "khoon", "mahwari", "salam",
    "assalam", "aoa", "haan", "ji", "bacha", "hamal", "pait", "sar", "bukhar", "pani", "nahana", "kamar", "doodh",
    "aaj", "kal", "din", "ghar", "bachat", "bechey", "beche", "packet", "naqad", "udhaar", "mahine", "sakti", "sakta",
}
ENGLISH_MARKERS = {
    "is", "the", "my", "i", "what", "how", "when", "should", "can", "normal", "pain", "after", "during", "do", "does",
    "it", "a", "an", "have", "am", "are", "to", "of", "why", "bleeding", "pregnant", "pregnancy", "period", "periods",
    "hello", "hi", "please", "much", "many", "often", "change", "baby", "sold", "today", "and", "with", "safe",
}

DIACRITICS = re.compile(r"[ً-ٰٟۖ-ۭـ]")
EASTERN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
LETTER_UNIFY = str.maketrans({"ي": "ی", "ى": "ی", "ئ": "ی", "ك": "ک", "ڪ": "ک", "ۃ": "ہ", "ة": "ہ", "ه": "ہ",
                              "أ": "ا", "إ": "ا", "آ": "ا", "ؤ": "و", "۔": " ", "،": " ", "؟": " ", "؛": " "})

ROMAN_VARIANTS = {
    "me": "mein", "main": "mein", "mai": "mein", "mn": "mein", "men": "mein", "hy": "hai", "he": "hai", "h": "hai",
    "ha": "hai", "nhi": "nahi", "nai": "nahi", "nahin": "nahi", "nahe": "nahi", "kia": "kya", "kiya": "kya", "q": "kyun",
    "kyu": "kyun", "kiun": "kyun", "drd": "dard", "dardd": "dard", "khun": "khoon", "khon": "khoon", "khoun": "khoon",
    "periods": "period", "piriyad": "period", "mc": "period", "mens": "period", "menses": "period", "maahwari": "mahwari",
    "mahvari": "mahwari", "mahawari": "mahwari", "haiz": "mahwari", "pet": "pait", "pate": "pait", "pregnent": "pregnant",
    "pregnancy": "pregnant", "preganent": "pregnant", "hamla": "hamal", "hamil": "hamal", "haamla": "hamal",
    "nahaana": "nahana", "nahane": "nahana", "naha": "nahana", "nahaon": "nahana", "nahaun": "nahana", "ghusal": "nahana",
    "ghusl": "nahana", "dilivery": "delivery", "delivry": "delivery", "dlivery": "delivery", "bachay": "bacha",
    "bachy": "bacha", "bachche": "bacha", "bacchay": "bacha", "bachcha": "bacha", "bachey": "bacha", "baby": "bacha",
    "pads": "pad", "paid": "pad", "badloon": "badlon", "badlun": "badlon", "badalna": "badlon", "badlein": "badlon",
    "bukhaar": "bukhar", "bokhar": "bukhar", "chahye": "chahiye", "chahiay": "chahiye", "chaiye": "chahiye",
    "bohot": "bohat", "bahut": "bohat", "bht": "bohat", "buhat": "bohat", "ziada": "zyada", "zada": "zyada",
    "khana": "khana", "khaon": "khaoon", "khaun": "khaoon", "khaoun": "khaoon", "doodh": "doodh", "dudh": "doodh",
    "feed": "doodh", "feeding": "doodh", "breastfeeding": "doodh", "udasi": "udaas", "udaasi": "udaas",
    "checkup": "checkup", "chekup": "checkup", "check": "checkup",
}

STOPWORDS = {
    # Roman Urdu
    "ka", "ki", "ke", "ko", "hai", "hain", "mein", "se", "kya", "to", "aur", "bhi", "ya", "mujhe", "meri", "mera", "mere",
    "hoon", "hun", "ho", "raha", "rahi", "rahe", "tha", "thi", "par", "pe", "ye", "yeh", "wo", "woh", "jab", "agar", "kar",
    "karna", "karun", "karoon", "sakti", "sakta", "chahiye", "ji", "please", "plz", "kuch", "koi", "apna", "apni", "ap",
    "aap", "hum", "ham", "tum", "ne", "gaya", "gayi", "gai", "liye", "lia", "liya", "wala", "wali", "baat",
    # English
    "the", "a", "an", "is", "are", "am", "i", "my", "me", "to", "of", "in", "on", "and", "or", "do", "does", "what",
    "how", "when", "why", "can", "should", "it", "be", "with", "for", "at", "this", "that", "have", "has", "will", "much",
    # Urdu (after letter unify)
    "کا", "کی", "کے", "کو", "ہے", "ہیں", "میں", "سے", "کیا", "تو", "اور", "بھی", "یا", "مجھے", "میری", "میرا", "میرے",
    "ہوں", "ہو", "رہا", "رہی", "رہے", "تھا", "تھی", "پر", "یہ", "وہ", "جب", "اگر", "کر", "کرنا", "کروں", "سکتی", "چاہیے",
    "جی", "کچھ", "کوئی", "اپنا", "اپنی", "اپ", "نے", "گیا", "گئی", "لیے", "لئے", "والا", "والی",
    # Sindhi (after letter unify)
    "اہی", "اہن", "جو", "جی", "۾", "سان", "تے", "کی", "تہ", "ہن", "ہی", "مان", "مون", "توہان",
}


def detect(text: str) -> str | None:
    """Guess 'ur', 'sd', 'ro' or 'en'. None when there is too little text to tell."""
    if not text:
        return None
    arabic = len(ARABIC.findall(text))
    latin = len(LATIN.findall(text))
    if arabic >= 2 and arabic >= latin:
        words = set(re.findall(r"[؀-ۿ]+", text))
        if any(ch in SINDHI_LETTERS for ch in text) or words & SINDHI_WORDS:
            return "sd"
        return "ur"
    if latin >= 2:
        words = re.findall(r"[a-z]+", text.lower())
        ro = sum(1 for w in words if ROMAN_VARIANTS.get(w, w) in ROMAN_MARKERS)
        en = sum(1 for w in words if w in ENGLISH_MARKERS)
        if ro + en < 2:  # one word is not enough to switch her language
            return None
        return "ro" if ro >= en else "en"
    return None


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "").lower()
    t = t.translate(EASTERN_DIGITS)
    t = DIACRITICS.sub("", t)
    t = t.translate(LETTER_UNIFY)
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def words(text: str) -> list[str]:
    return [ROMAN_VARIANTS.get(w, w) for w in normalize(text).split()]


def tokens(text: str) -> list[str]:
    """Meaningful words for matching: spelling variants unified, filler words removed."""
    return [w for w in words(text) if w not in STOPWORDS and not w.isdigit()]


def to_int(text: str) -> int | None:
    t = normalize(text)
    t = re.sub(r"\b(pkr|rs|rupay|rupaye|rupees|rupee|روپے|روپیہ|روپیا|رپیا)\b", " ", t)
    t = t.replace(",", "").strip()
    m = re.fullmatch(r"\d{1,7}", t.replace(" ", ""))
    return int(m.group()) if m else None


MONTHS = {"jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4, "may": 5, "jun": 6,
          "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
          "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
          "جنوری": 1, "فروری": 2, "مارچ": 3, "اپریل": 4, "مئی": 5, "مءی": 5, "جون": 6, "جولائی": 7, "جولایی": 7,
          "اگست": 8, "ستمبر": 9, "اکتوبر": 10, "نومبر": 11, "دسمبر": 12}


def parse_date(text: str, today: date) -> date | None:
    """'15-03-2027', '15/3/27', '15 march 2027', '15 mar', 'aaj' / 'today' / 'آج'."""
    t = normalize(text)
    if t in {"aaj", "aj", "today", "اج", "اڄ"}:
        return today
    if t in {"kal", "yesterday", "کل"}:
        return today - timedelta(days=1)
    m = re.fullmatch(r"(\d{1,2})[\s/.\-_]+(\d{1,2})[\s/.\-_]+(\d{2,4})", t) or \
        re.fullmatch(r"(\d{1,2}) (\d{1,2}) (\d{2,4})", t)
    if m:
        d, mo, y = (int(x) for x in m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2}) ([a-z؀-ۿ]+)(?: (\d{2,4}))?", t)
        if not m or m.group(2) not in MONTHS:
            return None
        d, mo = int(m.group(1)), MONTHS[m.group(2)]
        y = int(m.group(3)) if m.group(3) else today.year
        if not m.group(3):
            guess = _safe_date(y, mo, d)
            if guess and guess < today - timedelta(days=200):
                y += 1
    if y < 100:
        y += 2000
    return _safe_date(y, mo, d)


def _safe_date(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None
