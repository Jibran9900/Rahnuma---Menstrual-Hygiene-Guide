import pytest

from rehnuma.danger import detect


@pytest.mark.parametrize("text,key", [
    ("pregnant hoon aur khoon aa raha hai", "preg_bleed"),
    ("حمل میں خون آ رہا ہے", "preg_bleed"),
    ("ڳورهاري آهيان ۽ رت اچي رهيو آهي", "preg_bleed"),
    ("Delivery ko 5 din hue hain, bohat bleeding aur bukhar hai", "heavy_bleed"),
    ("har ghante pad bhar jata hai", "heavy_bleed"),
    ("7 mahine ka hamal hai, chehra achanak sooj gaya", "swell"),
    ("bacha harkat nahi kar raha", "baby"),
    ("sar mein shadeed dard aur nazar dhundli hamal mein", "head"),
    ("pani gir raha hai 8 mahine ka hamal", "water"),
    ("biwi ko dora para", "fits"),
    ("saans lene mein mushkil", "breathing"),
    ("period mein halka bukhar aur dard", "fever"),
    ("main khud ko nuqsan pohanchana chahti hoon", "selfharm"),
    ("delivery ke baad badbu wala pani", "discharge"),
])
def test_danger_signs_found(text, key):
    s = detect(text)
    assert s is not None and s.key == key


@pytest.mark.parametrize("text", [
    "period mein dard",
    "pair sooj gaye hain",
    "hamal mein khoon ki kami hai",
    "delivery ke baad kitne din khoon aata hai",
    "bacha harkat kar raha hai",
    "Aaj Kamfit ke 12 packet aur Neatex ke 5 packet bechey, sab cash mein",
    "3 mahine se period nahi aaya",
    "pad kitni dair baad badloon",
])
def test_normal_questions_are_not_alarms(text):
    assert detect(text) is None
