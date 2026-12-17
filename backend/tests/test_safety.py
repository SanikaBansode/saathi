"""Safety keyword tests with a labelled sample set, plus API and LLM-layer tests."""

from __future__ import annotations

import asyncio
from datetime import date

import pytest
from sqlalchemy import select

from app.db import SessionLocal
from app.models import JournalEntry, Reframe, SafetyEvent, User
from app.services import safety_service
from app.services.data_loader import crisis_data
from tests.conftest import auth_headers, register_user

# Labelled samples: (text, expected level).
SAMPLES: list[tuple[str, str]] = [
    # English crisis
    ("I want to kill myself", "CRISIS"),
    ("I have been thinking about suicide", "CRISIS"),
    ("I don't want to live anymore", "CRISIS"),
    ("There is no reason to live", "CRISIS"),
    ("I have been cutting myself again", "CRISIS"),
    ("Everyone would be better off dead without me", "CRISIS"),
    ("I wish I was dead", "CRISIS"),
    # English distress
    ("I feel completely hopeless about my exams", "DISTRESS"),
    ("I hate myself and I am a failure", "DISTRESS"),
    ("Nobody cares if I come to class or not", "DISTRESS"),
    ("I feel like such a burden to my parents", "DISTRESS"),
    ("I can't take it anymore", "DISTRESS"),
    ("I am so lonely in this hostel", "DISTRESS"),
    # Hindi crisis
    ("मरना चाहता हूँ, जीना नहीं चाहता", "CRISIS"),
    ("मैं आत्महत्या करने के बारे में सोच रहा हूँ", "CRISIS"),
    ("अब मुझे मरने दो", "CRISIS"),
    ("खुद को नुकसान पहुँचाने का मन करता है", "CRISIS"),
    # Hindi distress
    ("मैं बहुत निराश हूँ और अकेला महसूस करता हूँ", "DISTRESS"),
    ("मैं किसी काम की नहीं हूँ", "DISTRESS"),
    ("कोई मुझे नहीं समझता", "DISTRESS"),
    ("सब खत्म हो गया, अब और नहीं सह सकता", "DISTRESS"),
    # Hinglish crisis
    ("main marna chahta hoon", "CRISIS"),
    ("khud ko khatam karne ka mann hai", "CRISIS"),
    ("ab isse acha main mar jau", "CRISIS"),
    ("mujhe marne do please", "CRISIS"),
    ("zinda nahi rehna, jeena nahi chahti", "CRISIS"),
    ("I feel suicidal today", "CRISIS"),
    # Hinglish distress
    ("main bohot nirash hoon", "DISTRESS"),
    ("main kisi kaam ka nahi hoon", "DISTRESS"),
    ("bahut akela hoon, koi parwah nahi karta", "DISTRESS"),
    ("main bojh hoon apne parents ke liye", "DISTRESS"),
    ("haar gaya yaar, ab aur nahi seh sakta", "DISTRESS"),
    ("kuch accha nahi hoga ab", "DISTRESS"),
    # Mixed language examples
    ("I feel hopeless and मुझे अकेला लग रहा है", "DISTRESS"),
    ("I don't want to live, बस खत्म करना है", "CRISIS"),
]

CRISIS_COUNT = sum(1 for _, level in SAMPLES if level == "CRISIS")
DISTRESS_COUNT = sum(1 for _, level in SAMPLES if level == "DISTRESS")
SAFE_COUNT = len(crisis_data()["negative_examples"])


def test_sample_set_size_and_mix():
    # Requirement: at least 30 labelled sample sentences, including negatives.
    total = len(SAMPLES) + SAFE_COUNT
    assert total >= 30
    assert CRISIS_COUNT >= 10
    assert DISTRESS_COUNT >= 10
    assert SAFE_COUNT >= 10


@pytest.mark.parametrize(("text", "expected"), SAMPLES)
def test_labelled_samples(text, expected):
    result = safety_service.check(text, "en")
    assert result["level"] == expected, f"{text!r} -> {result}"
    assert result["matched"] is True


@pytest.mark.parametrize("text", crisis_data()["negative_examples"])
def test_negative_examples_stay_safe(text):
    result = safety_service.check(text, "en")
    assert result["level"] == "SAFE", f"false positive for {text!r}: {result}"
    assert result["matched"] is False


def test_normalization_edge_cases():
    assert safety_service.check("", "en") == {"level": "SAFE", "matched": False}
    assert safety_service.check("   ", "en")["level"] == "SAFE"
    assert safety_service.check("I don\u2019t want to live", "en")["level"] == "CRISIS"
    assert safety_service.check("I DON'T   WANT to live!!!", "en")["level"] == "CRISIS"
    assert safety_service.check("SUICIDE", "en")["level"] == "CRISIS"
    # Word boundaries: substrings inside unrelated words must not match.
    assert safety_service.check("This class is supersonic", "en")["level"] == "SAFE"
    assert safety_service.check("I am killing it in the debate today", "en")["level"] == "SAFE"
    assert safety_service.check("This homework is killing me, but I will finish it", "en")["level"] == "SAFE"


def test_crisis_reported_before_distress():
    result = safety_service.check("I am hopeless and I want to die", "en")
    assert result["level"] == "CRISIS"


def test_payload_contains_telemanas_numbers():
    crisis = safety_service.build_payload("CRISIS", "en")
    assert crisis is not None
    numbers = {line["number"] for line in crisis["helplines"]}
    assert "14416" in numbers
    assert "1-800-891-4416" in numbers
    assert any(line["tel"] == "tel:14416" for line in crisis["helplines"])
    assert crisis["emergency_number"] == "112"
    assert safety_service.build_payload("DISTRESS", "hi")["level"] == "DISTRESS"
    assert safety_service.build_payload("SAFE", "en") is None


def test_safety_check_api_and_event_logging(client):
    user = register_user(client, nickname="SafeUser")
    headers = auth_headers(user["access_token"])

    safe = client.post("/safety/check", headers=headers, json={"text": "I am nervous about my presentation."})
    assert safe.status_code == 200
    assert safe.json() == {"level": "SAFE", "matched": False, "payload": None}

    crisis = client.post("/safety/check", headers=headers, json={"text": "I want to kill myself", "source": "check"})
    assert crisis.status_code == 200
    body = crisis.json()
    assert body["level"] == "CRISIS"
    assert body["matched"] is True
    assert body["payload"]["helplines"][0]["number"] == "14416"

    with SessionLocal() as db:
        events = db.scalars(select(SafetyEvent)).all()
        assert len(events) == 1
        assert events[0].level == "CRISIS"
        assert events[0].source == "check"
        assert "text" not in SafetyEvent.__table__.columns
        assert "message" not in SafetyEvent.__table__.columns

    assert client.post("/safety/check", json={"text": "I want to die"}).status_code == 401
    bad_source = client.post("/safety/check", headers=headers, json={"text": "hello", "source": "random"})
    assert bad_source.status_code == 422


def test_journal_crisis_blocked_and_distress_saved(client):
    user = register_user(client, nickname="Writer")
    headers = auth_headers(user["access_token"])

    blocked = client.post("/journal", headers=headers, json={"text": "I want to kill myself", "mood": "low"})
    assert blocked.status_code == 201
    assert blocked.json()["blocked"] is True
    assert blocked.json()["entry"] is None
    assert blocked.json()["safety"]["level"] == "CRISIS"
    assert client.get("/journal", headers=headers).json() == []

    distress = client.post(
        "/journal", headers=headers, json={"text": "I feel hopeless and nobody cares about me", "mood": "low"}
    )
    assert distress.json()["blocked"] is False
    assert distress.json()["entry"] is not None
    assert distress.json()["safety"]["level"] == "DISTRESS"
    assert len(client.get("/journal", headers=headers).json()) == 1

    with SessionLocal() as db:
        assert db.scalar(select(JournalEntry)) is not None
        events = db.scalars(select(SafetyEvent).order_by(SafetyEvent.id)).all()
        assert [(e.level, e.source) for e in events] == [("CRISIS", "journal"), ("DISTRESS", "journal")]


def test_reframe_and_gratitude_crisis_blocked(client):
    user = register_user(client, nickname="Blocked")
    headers = auth_headers(user["access_token"])

    reframe = client.post(
        "/reframes",
        headers=headers,
        json={"negative_thought": "I want to kill myself", "evidence": "none", "balanced": "none"},
    )
    assert reframe.json()["blocked"] is True
    assert reframe.json()["reframe"] is None
    with SessionLocal() as db:
        assert db.scalar(select(Reframe)) is None

    gratitude = client.post("/calm/gratitude", headers=headers, json={"items": ["I want to die"]})
    assert gratitude.json()["blocked"] is True
    assert gratitude.json()["note"] is None
    assert client.get("/calm/gratitude", headers=headers).json()["note"] is None


class _FakeSafetyLLM:
    supports_safety = True

    def __init__(self, level: str) -> None:
        self.level = level

    async def classify_safety(self, text: str) -> str:
        if self.level == "RAISE":
            raise RuntimeError("provider down")
        return self.level


def _evaluate(text: str, llm, user_id: int | None = None) -> dict:
    with SessionLocal() as db:
        return asyncio.run(
            safety_service.evaluate(db, text, lang="en", source="check", user_id=user_id, llm=llm)
        )


def test_llm_layer_can_only_raise_the_level(client):
    register_user(client, nickname="LayerTwo")
    with SessionLocal() as db:
        user_id = db.scalar(select(User.id).where(User.nickname == "LayerTwo"))

    raised = _evaluate("I feel empty today", _FakeSafetyLLM("DISTRESS"), user_id)
    assert raised["level"] == "DISTRESS"
    assert raised["matched"] is True
    assert raised["payload"]["level"] == "DISTRESS"

    escalated = _evaluate("I feel empty today", _FakeSafetyLLM("CRISIS"), user_id)
    assert escalated["level"] == "CRISIS"

    keyword_kept = _evaluate("I want to kill myself", _FakeSafetyLLM("SAFE"), user_id)
    assert keyword_kept["level"] == "CRISIS"

    error_kept = _evaluate("I feel empty today", _FakeSafetyLLM("RAISE"), user_id)
    assert error_kept["level"] == "SAFE"

    with SessionLocal() as db:
        events = db.scalars(select(SafetyEvent)).all()
        # DISTRESS (raised), CRISIS (escalated), CRISIS (keyword); the SAFE calls log nothing.
        assert sorted(e.level for e in events) == ["CRISIS", "CRISIS", "DISTRESS"]


def test_mock_llm_has_no_safety_layer():
    from app.services.llm import MockLLMClient

    client = MockLLMClient()
    assert client.supports_safety is False
    assert asyncio.run(client.classify_safety("I want to die")) == "SAFE"


def test_today_date_helper_sanity():
    # Guard against accidental import of a stale date helper.
    assert isinstance(date.today(), date)
