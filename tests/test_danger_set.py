"""Runs the danger sign test set in tests/data/danger_phrases.json."""
import json
from pathlib import Path

import pytest

from rehnuma.danger import detect

DATA = json.loads((Path(__file__).parent / "data" / "danger_phrases.json").read_text(encoding="utf-8"))
SIGNS = [(key, text) for key, texts in DATA["signs"].items() for text in texts]


def test_the_set_is_big_enough():
    assert len(SIGNS) >= 200 and len(DATA["calm"]) >= 50


@pytest.mark.parametrize("key,text", SIGNS)
def test_danger_sign_raised(key, text):
    s = detect(text)
    assert s is not None, f"missed: {text}"
    assert s.key == key, f"{text}: got {s.key}, expected {key}"


@pytest.mark.parametrize("text", DATA["calm"])
def test_everyday_question_is_calm(text):
    assert detect(text) is None
