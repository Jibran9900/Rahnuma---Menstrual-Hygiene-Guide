"""Agent Hisaab: read a sales note (typed or spoken) into pack counts. Plain rules, no AI, and agents confirm
every entry before it is saved. Money totals are worked out in code from the price list."""
from __future__ import annotations

import re

from .lang import normalize

NUM_WORDS = {
    "ek": 1, "aik": 1, "one": 1, "do": 2, "two": 2, "teen": 3, "tin": 3, "three": 3, "char": 4, "chaar": 4, "four": 4,
    "panch": 5, "paanch": 5, "five": 5, "chay": 6, "chhe": 6, "che": 6, "chhay": 6, "six": 6, "saat": 7, "sat": 7,
    "seven": 7, "aath": 8, "ath": 8, "eight": 8, "nau": 9, "nine": 9, "das": 10, "dus": 10, "ten": 10, "gyarah": 11,
    "giyarah": 11, "eleven": 11, "barah": 12, "baara": 12, "bara": 12, "twelve": 12, "terah": 13, "chaudah": 14,
    "pandrah": 15, "fifteen": 15, "solah": 16, "satrah": 17, "atharah": 18, "unnees": 19, "bees": 20, "twenty": 20,
    "pachees": 25, "tees": 30, "thirty": 30, "chalees": 40, "chalis": 40, "forty": 40, "pachaas": 50, "pachas": 50,
    "fifty": 50, "sau": 100, "hundred": 100,
    # Urdu (letters unified by normalize)
    "ایک": 1, "دو": 2, "تین": 3, "چار": 4, "پانچ": 5, "چھ": 6, "سات": 7, "اٹھ": 8, "نو": 9, "دس": 10, "گیارہ": 11,
    "بارہ": 12, "پندرہ": 15, "بیس": 20, "پچیس": 25, "تیس": 30, "چالیس": 40, "پچاس": 50, "سو": 100,
    # Sindhi
    "ہک": 1, "ٻہ": 2, "ٽی": 3, "پنج": 5, "ڇہہ": 6, "ست": 7, "اٺ": 8, "ڏہہ": 10, "ٻارہن": 12, "ویہہ": 20,
}
PRODUCT_PATTERNS = {
    "Kamfit": re.compile(r"kam ?fe?e?i?t|camfit|کیمفٹ|کامفٹ|کم فٹ|کیم فٹ|کیمفٽ|ڪيمفٽ"),
    "Neatex": re.compile(r"nee?a?t ?ex|nitex|neetex|نیٹیکس|نیٹ ایکس|نیٹکس|نیٽیکس|نيٽيڪس"),
}
PAY_PATTERNS = (
    ("wallet", re.compile(r"jazz ?cash|easy ?paisa|wallet|mobile account|والٹ|جاز کیش|ایزی پیسہ|والٽ")),
    ("credit", re.compile(r"udhaar|udhar|udhaar|credit|qarz|ادھار|قرض|اوڌر")),
    ("cash", re.compile(r"\bcash\b|naqad|naqd|نقد|کیش")),
)


def parse_sales(text: str) -> tuple[list[tuple[str, int]], str]:
    """'Aaj Kamfit ke 12 packet aur Neatex ke 5 packet bechey, sab cash mein' -> ([('Kamfit', 12), ('Neatex', 5)], 'cash')"""
    t = normalize(text)
    for name, pat in PRODUCT_PATTERNS.items():
        t = pat.sub(f" @{name} ", t)
    words = t.split()
    nums: dict[int, int] = {}
    for i, w in enumerate(words):
        if w.isdigit() and 0 < int(w) < 10000:
            nums[i] = int(w)
        elif w in NUM_WORDS:
            nums[i] = NUM_WORDS[w]
    used: set[int] = set()
    totals: dict[str, int] = {}
    order: list[str] = []
    for i, w in enumerate(words):
        if not w.startswith("@"):
            continue
        name = w[1:]
        best = None
        for j in sorted(nums, key=lambda j: (abs(j - i), j > i)):
            if j in used or abs(j - i) > 4:
                continue
            between = words[min(i, j) + 1:max(i, j)]
            if any(x.startswith("@") for x in between):
                continue
            best = j
            break
        if best is not None:
            used.add(best)
            totals[name] = totals.get(name, 0) + nums[best]
            if name not in order:
                order.append(name)
    pay = next((k for k, p in PAY_PATTERNS if p.search(t)), "unknown")
    return [(n, totals[n]) for n in order], pay
