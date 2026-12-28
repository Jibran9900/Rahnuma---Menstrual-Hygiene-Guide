from datetime import date

from rehnuma.lang import detect, normalize, parse_date, to_int, tokens


def test_detect_scripts():
    assert detect("ماہواری میں درد ہے") == "ur"
    assert detect("ڇا حيض ۾ وهنجي سگهان ٿي") == "sd"
    assert detect("period mein dard ho raha hai") == "ro"
    assert detect("Is period pain normal?") == "en"


def test_single_word_does_not_switch_language():
    assert detect("PERIOD") is None
    assert detect("haan") is None
    assert detect("12") is None


def test_normalize_unifies_letters_and_digits():
    assert normalize("ڪيمفٽ ۱۲") == normalize("کیمفٽ 12")
    assert "12" in normalize("۱۲ پیکٹ")


def test_tokens_drop_filler_and_unify_spelling():
    assert tokens("mujhe period me drd hy") == ["period", "dard"]


def test_to_int_reads_amounts():
    assert to_int("PKR 1,000") == 1000
    assert to_int("500 rupay") == 500
    assert to_int("۵۰۰") == 500
    assert to_int("five hundred") is None


def test_parse_date_formats():
    today = date(2026, 11, 29)
    assert parse_date("15-03-2027", today) == date(2027, 3, 15)
    assert parse_date("15/3/27", today) == date(2027, 3, 15)
    assert parse_date("15 march 2027", today) == date(2027, 3, 15)
    assert parse_date("aaj", today) == today
    assert parse_date("31-02-2027", today) is None
