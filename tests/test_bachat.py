from datetime import timedelta

from conftest import PHONE, TODAY, Chat


def start_plan(chat, months="6", goal_choice="2"):
    chat.join()
    chat.say("BACHAT")
    chat.say("haan")
    chat.say("1")          # link wallet
    chat.say(months)       # months pregnant
    return chat.say(goal_choice)


def test_bachat_promise_and_age_check(chat):
    chat.join()
    out = chat.say("BACHAT")
    assert "kabhi nahi rakhti" in out and "18" in out


def test_under_18_gets_health_only(chat):
    chat.join()
    chat.say("BACHAT")
    out = chat.say("nahi")
    assert "18 saal" in out
    assert "18 saal" in chat.say("BACHAT")


def test_months_give_due_date_and_weekly_target(chat):
    out = start_plan(chat)
    assert "plan tayyar" in out
    assert "PKR 650" in out          # 8,000 over 13 weeks, rounded up to 50
    assert "Hafta 27" in out


def test_due_date_typed(chat):
    chat.join()
    chat.say("BACHAT"); chat.say("haan"); chat.say("1")
    due = (TODAY + timedelta(weeks=10)).strftime("%d-%m-%Y")
    out = chat.say(due)
    assert "10 hafte" in out


def test_bad_due_date(chat):
    chat.join()
    chat.say("BACHAT"); chat.say("haan"); chat.say("1")
    assert "theek nahi" in chat.say("01-01-2020")


def test_custom_goal_amount(chat):
    chat.join()
    chat.say("BACHAT"); chat.say("haan"); chat.say("1"); chat.say("6")
    out = chat.say("10000")
    assert "PKR 10,000" in out


def test_save_now_updates_balance(chat, engine):
    start_plan(chat)
    out = chat.say("1")
    assert "Shabash" in out and "PKR 650 / PKR 8,000" in out
    assert engine.wallet.balance(engine.uid(PHONE)) == 650
    assert "Demo wallet" in out


def test_weekly_target_falls_as_she_saves(chat):
    start_plan(chat)
    chat.say("1")
    out = chat.say("BACHAT")
    assert "Is hafte ka target: PKR 600" in out


def test_other_amount_and_limits(chat, engine):
    start_plan(chat)
    chat.say("BACHAT")
    chat.tap("b:other")
    assert "darmiyan" in chat.say("10")
    chat.say("1200")
    assert engine.wallet.balance(engine.uid(PHONE)) == 1200


def test_family_top_up_from_another_phone(chat, engine):
    start_plan(chat)
    chat.say("BACHAT")
    out = chat.tap("b:family")
    code = [w.strip("*") for w in out.split() if w.strip("*").startswith("RB")][0]
    family = Chat(engine, phone="923009999999")
    assert "bhej diye" in family.say(f"TOPUP {code} 1000")
    assert engine.wallet.balance(engine.uid(PHONE)) == 1000
    assert engine.db.get_user(engine.uid("923009999999")) is None  # family member is not signed up
    assert "nahi mila" in family.say("TOPUP RB0001 1000")


def test_use_savings_for_hospital(chat, engine):
    start_plan(chat)
    chat.say("1")  # saves 650
    chat.say("BACHAT")
    chat.tap("b:use")
    chat.tap("use:hospital")
    assert "sirf" in chat.say("5000")
    chat.tap("use:hospital")
    out = chat.say("500")
    assert "ada ho gaye" in out
    assert engine.wallet.balance(engine.uid(PHONE)) == 150


def test_history_lists_entries(chat):
    start_plan(chat)
    chat.say("1")
    chat.say("BACHAT")
    out = chat.tap("b:history")
    assert "Bachat" in out and "650" in out


def test_privacy_hides_amounts(chat):
    start_plan(chat)
    chat.say("1")
    chat.say("MENU"); chat.tap("m:settings")
    assert "PKR ••••" in chat.tap("set:privacy")
    out = chat.say("BACHAT")
    assert "PKR ••••" in out and "650" not in out and out.startswith("Rehnuma 🌸")
    assert "PKR 650" in chat.say("DIKHAO")


def test_hospital_bag_and_baby_born_late_in_pregnancy(chat, engine):
    start_plan(chat, months="8")
    out = chat.say("BACHAT")
    assert "Hospital bag" in out and "Baby aa gaya" in out
    out = chat.tap("b:bag")
    assert "1. ⬜" in out
    assert "1. ✅" in chat.say("1")
    chat.say("0")
    out = chat.tap("b:born")
    assert "mubarak" in out
    out = chat.tap("born:buffer")
    out = chat.tap("buf:200")
    assert "Emergency fund" in out and "PKR 5,200" in out
