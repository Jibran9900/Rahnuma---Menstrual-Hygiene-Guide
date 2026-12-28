import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from rehnuma.app import create_app
from rehnuma.config import Settings
from rehnuma.replies import Image, Options, Text
from rehnuma.whatsapp import parse_webhook, to_payload

SECRET = "test-app-secret"


class FakeSender:
    def __init__(self):
        self.sent = []

    def send(self, to, reply):
        self.sent.append((to, reply))
        return True

    def download_media(self, media_id):
        return b"fake-audio"


@pytest.fixture
def setup(tmp_path):
    s = Settings.from_env({"WHATSAPP_TOKEN": "t", "WHATSAPP_PHONE_NUMBER_ID": "1", "WHATSAPP_APP_SECRET": SECRET,
                           "WHATSAPP_VERIFY_TOKEN": "RehnumaVerify2026", "REHNUMA_SALT": "x" * 48,
                           "REHNUMA_DB": str(tmp_path / "r.db"),
                           "REHNUMA_APPROVED_ONLY": "0", "REHNUMA_ALLOW_UNREVIEWED": "1",
                           "REHNUMA_DB_KEY": "k" * 40})
    sender = FakeSender()
    app = create_app(s, sender=sender, transcriber=lambda data, lang, model: "mahwari mein nahana chahiye")
    return TestClient(app), sender


def signed(body: dict):
    raw = json.dumps(body).encode()
    sig = "sha256=" + hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    return raw, {"x-hub-signature-256": sig, "content-type": "application/json"}


def message(mid, **m):
    return {"entry": [{"changes": [{"value": {"messages": [{"from": "923001234567", "id": mid, **m}]}}]}]}


def test_settings_problems_block_start():
    with pytest.raises(RuntimeError, match="REHNUMA_SALT"):
        create_app(Settings.from_env({}), sender=FakeSender())


def test_webhook_verification(setup):
    client, _ = setup
    ok = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "RehnumaVerify2026", "hub.challenge": "42"})
    assert ok.status_code == 200 and ok.text == "42"
    assert client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "1"}).status_code == 403


def test_bad_signature_is_rejected(setup):
    client, sender = setup
    r = client.post("/webhook", content=b"{}", headers={"x-hub-signature-256": "sha256=00"})
    assert r.status_code == 401 and sender.sent == []


def test_message_gets_reply_once(setup):
    client, sender = setup
    raw, h = signed(message("wamid.1", type="text", text={"body": "salam"}))
    assert client.post("/webhook", content=raw, headers=h).status_code == 200
    assert "Rehnuma" in sender.sent[0][1].body
    client.post("/webhook", content=raw, headers=h)  # Meta retry: same id
    assert len(sender.sent) == 1


def test_button_and_voice_note(setup):
    client, sender = setup
    for i, msg in enumerate([dict(type="text", text={"body": "salam"}),
                             dict(type="interactive", interactive={"type": "button_reply", "button_reply": {"id": "c:yes", "title": "Haan"}}),
                             dict(type="text", text={"body": "Karachi"}),
                             dict(type="audio", audio={"id": "media1"})]):
        raw, h = signed(message(f"wamid.{i}", **msg))
        client.post("/webhook", content=raw, headers=h)
    assert "nahana mehfooz" in sender.sent[-2][1].body
    assert sender.sent[-1][1].options[0][0] == "nav:back"  # a way back under the answer


def test_health_and_static_cards(setup):
    client, _ = setup
    h = client.get("/health").json()
    assert h["ok"] and h["entries"] > 30
    assert client.get("/static/cards/swell.png").status_code == 200


def test_payload_shapes():
    assert to_payload("1", Text("hi"))["type"] == "text"
    b = to_payload("1", Options("q", [("a", "One"), ("b", "Two")]))
    assert b["interactive"]["type"] == "button"
    lst = to_payload("1", Options("q", [(str(i), f"Row {i}") for i in range(6)], "Chunein"))
    assert lst["interactive"]["type"] == "list" and len(lst["interactive"]["action"]["sections"][0]["rows"]) == 6
    assert to_payload("1", Image("cards/swell.png", "c"), "https://x.app")["image"]["link"] == "https://x.app/static/cards/swell.png"
    assert to_payload("1", Image("cards/swell.png", "caption"))["type"] == "text"


def test_parse_webhook_kinds():
    got = parse_webhook(message("m1", type="sticker", sticker={}))
    assert got[0].kind == "unsupported"
