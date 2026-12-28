"""Phone numbers are never stored. Each woman is a salted, one way code."""
import hashlib
import hmac
import re


def normalize_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("0") and len(digits) == 11:  # 03xx local format
        digits = "92" + digits[1:]
    return digits


def user_id(phone: str, salt: str) -> str:
    if not salt:
        raise ValueError("REHNUMA_SALT is required")
    return hmac.new(salt.encode(), normalize_phone(phone).encode(), hashlib.sha256).hexdigest()[:32]
