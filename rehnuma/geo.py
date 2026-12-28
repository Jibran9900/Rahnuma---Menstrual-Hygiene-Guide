"""Where users write from, kept coarse: the country from the phone's calling code (the number itself is never stored)
and the city or district she types when she joins. Coordinates are city centres, for the dashboard map only."""
from __future__ import annotations

from .ids import normalize_phone

# Calling code -> ISO country. Longest code wins. Pakistan and the countries most Pakistanis work in come first.
CALLING_CODES = {
    "92": "PK", "971": "AE", "966": "SA", "974": "QA", "968": "OM", "965": "KW", "973": "BH", "44": "GB", "1": "US",
    "91": "IN", "93": "AF", "98": "IR", "880": "BD", "94": "LK", "977": "NP", "960": "MV", "86": "CN", "90": "TR",
    "60": "MY", "65": "SG", "61": "AU", "64": "NZ", "49": "DE", "33": "FR", "39": "IT", "34": "ES", "31": "NL",
    "32": "BE", "46": "SE", "47": "NO", "45": "DK", "353": "IE", "41": "CH", "43": "AT", "30": "GR", "351": "PT",
    "48": "PL", "7": "RU", "81": "JP", "82": "KR", "62": "ID", "66": "TH", "63": "PH", "84": "VN", "20": "EG",
    "27": "ZA", "254": "KE", "255": "TZ", "256": "UG", "234": "NG", "212": "MA", "962": "JO", "961": "LB",
    "964": "IQ", "963": "SY", "967": "YE", "994": "AZ", "998": "UZ", "992": "TJ", "993": "TM", "996": "KG",
    "55": "BR", "52": "MX", "54": "AR", "57": "CO",
}
# +1 is shared by the US and Canada; Canadian area codes are told apart so the map is right.
CANADA_AREAS = {"204", "226", "236", "249", "250", "289", "306", "343", "365", "403", "416", "418", "431", "437",
                "438", "450", "506", "514", "519", "548", "579", "581", "587", "604", "613", "639", "647", "672",
                "705", "709", "778", "780", "782", "807", "819", "825", "867", "873", "902", "905"}


def country_of(phone: str) -> str:
    """ISO country of a phone number, or '' if unknown."""
    digits = normalize_phone(phone)
    for n in (3, 2, 1):
        code = CALLING_CODES.get(digits[:n])
        if code:
            if code == "US" and digits[1:4] in CANADA_AREAS:
                return "CA"
            return code
    return ""


# District or city -> (latitude, longitude, province). Names match how the bot stores them.
PLACES: dict[str, tuple[float, float, str]] = {
    "Karachi": (24.86, 67.01, "Sindh"), "Hyderabad": (25.40, 68.37, "Sindh"), "Thatta": (24.75, 67.92, "Sindh"),
    "Sujawal": (24.61, 68.07, "Sindh"), "Badin": (24.66, 68.84, "Sindh"), "Larkana": (27.56, 68.21, "Sindh"),
    "Sukkur": (27.70, 68.86, "Sindh"), "Mirpurkhas": (25.53, 69.01, "Sindh"), "Tharparkar": (24.74, 69.80, "Sindh"),
    "Jamshoro": (25.43, 68.28, "Sindh"), "Matiari": (25.60, 68.45, "Sindh"), "Tando Allahyar": (25.46, 68.72, "Sindh"),
    "Tando Muhammad Khan": (25.12, 68.54, "Sindh"), "Sanghar": (26.05, 68.95, "Sindh"),
    "Shaheed Benazirabad": (26.25, 68.41, "Sindh"), "Dadu": (26.73, 67.78, "Sindh"), "Khairpur": (27.53, 68.76, "Sindh"),
    "Ghotki": (28.01, 69.32, "Sindh"), "Shikarpur": (27.96, 68.64, "Sindh"), "Jacobabad": (28.28, 68.44, "Sindh"),
    "Kashmore": (28.43, 69.58, "Sindh"), "Qambar Shahdadkot": (27.59, 68.00, "Sindh"), "Umerkot": (25.36, 69.74, "Sindh"),
    "Naushahro Feroze": (26.84, 68.12, "Sindh"),
    "Lahore": (31.55, 74.34, "Punjab"), "Rawalpindi": (33.60, 73.04, "Punjab"), "Multan": (30.20, 71.47, "Punjab"),
    "Faisalabad": (31.42, 73.08, "Punjab"), "Gujranwala": (32.16, 74.19, "Punjab"), "Sialkot": (32.49, 74.53, "Punjab"),
    "Bahawalpur": (29.40, 71.68, "Punjab"), "Sargodha": (32.08, 72.67, "Punjab"), "Rahim Yar Khan": (28.42, 70.30, "Punjab"),
    "Dera Ghazi Khan": (30.05, 70.63, "Punjab"), "Sahiwal": (30.66, 73.11, "Punjab"), "Jhelum": (32.94, 73.73, "Punjab"),
    "Islamabad": (33.69, 73.05, "Islamabad"),
    "Quetta": (30.18, 66.98, "Balochistan"), "Gwadar": (25.13, 62.32, "Balochistan"), "Turbat": (26.00, 63.04, "Balochistan"),
    "Hub": (25.05, 66.89, "Balochistan"),
    "Peshawar": (34.01, 71.58, "Khyber Pakhtunkhwa"), "Mardan": (34.20, 72.04, "Khyber Pakhtunkhwa"),
    "Abbottabad": (34.15, 73.21, "Khyber Pakhtunkhwa"), "Swat": (34.77, 72.36, "Khyber Pakhtunkhwa"),
    "Muzaffarabad": (34.37, 73.47, "Azad Kashmir"), "Gilgit": (35.92, 74.31, "Gilgit-Baltistan"),
}

PROVINCES = ("Sindh", "Punjab", "Khyber Pakhtunkhwa", "Balochistan", "Islamabad", "Gilgit-Baltistan", "Azad Kashmir")


def place(district: str | None) -> dict | None:
    """Map position of a stored district name, or None if it is not a known place."""
    p = PLACES.get(district or "")
    return {"lat": p[0], "lon": p[1], "province": p[2]} if p else None
