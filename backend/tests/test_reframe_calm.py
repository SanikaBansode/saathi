"""Reframe tool, affirmations and gratitude tests."""

from __future__ import annotations

import json
from datetime import date

from sqlalchemy import select

from app.db import SessionLocal
from app.models import GratitudeNote
from app.security import decrypt_text
from app.services.data_loader import affirmations
from tests.conftest import auth_headers, register_user


def test_reframe_suggest_create_and_list(client):
    user = register_user(client, nickname="Thinker", language="hi")
    headers = auth_headers(user["access_token"])

    suggested = client.post("/reframes/suggest", headers=headers, json={"negative_thought": "I am boring"})
    assert suggested.status_code == 200
    body = suggested.json()
    assert body["blocked"] is False
    assert body["safety"]["level"] == "SAFE"
    assert "I am boring" in body["suggested_thought"]
    assert any("\u0900" <= ch <= "\u097f" for ch in body["suggested_thought"])

    crisis = client.post("/reframes/suggest", headers=headers, json={"negative_thought": "I want to die"})
    assert crisis.json()["blocked"] is True
    assert crisis.json()["suggested_thought"] == ""
    assert crisis.json()["safety"]["level"] == "CRISIS"

    created = client.post(
        "/reframes",
        headers=headers,
        json={
            "negative_thought": "Everyone will laugh at me.",
            "evidence": "For: I was quiet last week. Against: nobody laughed when I asked a question.",
            "balanced": "Most people are busy with their notes. I can ask one question.",
        },
    )
    assert created.status_code == 201
    reframe = created.json()["reframe"]
    assert reframe["negative_thought"] == "Everyone will laugh at me."
    assert created.json()["blocked"] is False
    assert created.json()["safety"]["level"] == "SAFE"

    listed = client.get("/reframes", headers=headers).json()
    assert len(listed["items"]) == 1
    assert listed["items"][0]["balanced"].startswith("Most people")
    assert len(listed["examples"]) == 3
    assert any("\u0900" <= ch <= "\u097f" for ch in listed["examples"][0]["negative_thought"])


def test_reframe_validation_and_distress_banner(client):
    user = register_user(client, nickname="Framer")
    headers = auth_headers(user["access_token"])
    blank = {"negative_thought": "I am bad at talks", "evidence": "", "balanced": "I can learn."}
    assert client.post("/reframes", headers=headers, json=blank).status_code == 422

    distress = client.post(
        "/reframes",
        headers=headers,
        json={
            "negative_thought": "I am a failure and nobody cares",
            "evidence": "I failed one quiz.",
            "balanced": "One quiz is not my whole worth.",
        },
    )
    assert distress.status_code == 201
    assert distress.json()["blocked"] is False
    assert distress.json()["reframe"] is not None
    assert distress.json()["safety"]["level"] == "DISTRESS"


def test_affirmations_follow_language(client):
    user = register_user(client, nickname="CalmUser")
    headers = auth_headers(user["access_token"])
    english_lines = {item["en"] for item in affirmations()}
    hinglish_lines = {item["hinglish"] for item in affirmations()}
    english = client.get("/calm/affirmation", headers=headers).json()
    assert english["lang"] == "en"
    assert english["affirmation"] in english_lines
    hindi = client.get("/calm/affirmation?lang=hi", headers=headers).json()
    assert hindi["lang"] == "hi"
    assert any("\u0900" <= ch <= "\u097f" for ch in hindi["affirmation"])
    mixed = client.get("/calm/affirmation?lang=hinglish", headers=headers).json()
    assert mixed["affirmation"] in hinglish_lines
    assert client.get("/calm/affirmation").status_code == 401


def test_gratitude_saved_encrypted_and_updated_same_day(client):
    user = register_user(client, nickname="Grateful")
    headers = auth_headers(user["access_token"])
    items = ["My lab partner helped me.", "Chai and samosa.", "I spoke up once in class."]
    saved = client.post("/calm/gratitude", headers=headers, json={"items": items})
    assert saved.status_code == 201
    note = saved.json()["note"]
    assert note["items"] == items
    assert note["date"] == date.today().isoformat()
    assert saved.json()["blocked"] is False

    with SessionLocal() as db:
        row = db.scalar(select(GratitudeNote))
        assert row is not None
        assert row.items_encrypted != json.dumps(items)
        assert "lab partner" not in row.items_encrypted
        assert json.loads(decrypt_text(row.items_encrypted)) == items

    today = client.get("/calm/gratitude", headers=headers).json()
    assert today["note"]["items"] == items

    # Saving again on the same day replaces today's note.
    updated = client.post("/calm/gratitude", headers=headers, json={"items": ["A quiet cup of tea."]})
    assert updated.json()["note"]["items"] == ["A quiet cup of tea."]
    with SessionLocal() as db:
        rows = db.scalars(select(GratitudeNote)).all()
        assert len(rows) == 1


def test_gratitude_validation_and_distress(client):
    user = register_user(client, nickname="Thankful")
    headers = auth_headers(user["access_token"])
    assert client.post("/calm/gratitude", headers=headers, json={"items": []}).status_code == 422
    assert client.post("/calm/gratitude", headers=headers, json={"items": ["a", "b", "c", "d"]}).status_code == 422
    assert client.post("/calm/gratitude", headers=headers, json={"items": ["   "]}).status_code == 422
    assert client.post("/calm/gratitude", headers=headers, json={"items": ["x" * 201]}).status_code == 422

    distress = client.post(
        "/calm/gratitude", headers=headers, json={"items": ["I feel hopeless and nobody cares."]}
    )
    assert distress.status_code == 201
    assert distress.json()["blocked"] is False
    assert distress.json()["safety"]["level"] == "DISTRESS"
    assert client.post("/calm/gratitude", headers=headers, json={"items": ["I want to die"]}).json()["blocked"] is True
