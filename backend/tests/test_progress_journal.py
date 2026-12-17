"""Journal CRUD, mood check-in, progress summary/charts and account data tests."""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import (
    Assessment,
    JournalEntry,
    MoodCheckin,
    Reframe,
    RoleplaySession,
    User,
    UserChallenge,
)
from app.services import progress_service
from tests.conftest import auth_headers, register_user

QUIZ_ANSWERS = {"speaking": 2, "family": 3, "social": 1, "saying_no": 4, "exam_pressure": 2}


def test_journal_crud_and_owner_only_delete(client):
    owner = register_user(client, nickname="Diary")
    other = register_user(client, nickname="Nosy")
    owner_headers = auth_headers(owner["access_token"])
    other_headers = auth_headers(other["access_token"])

    created = client.post("/journal", headers=owner_headers, json={"text": "First entry.", "mood": "calm"})
    assert created.status_code == 201
    entry_id = created.json()["entry"]["id"]
    client.post("/journal", headers=owner_headers, json={"text": "Second entry.", "mood": "happy"})

    listed = client.get("/journal", headers=owner_headers).json()
    assert [e["text"] for e in listed] == ["Second entry.", "First entry."]
    assert client.get("/journal", headers=other_headers).json() == []

    assert client.delete(f"/journal/{entry_id}", headers=other_headers).status_code == 404
    assert client.delete(f"/journal/{entry_id}", headers=owner_headers).status_code == 204
    assert client.delete(f"/journal/{entry_id}", headers=owner_headers).status_code == 404
    assert [e["text"] for e in client.get("/journal", headers=owner_headers).json()] == ["Second entry."]

    assert client.post("/journal", headers=owner_headers, json={"text": "", "mood": "calm"}).status_code == 422
    assert client.post("/journal", headers=owner_headers, json={"text": "ok", "mood": "angry"}).status_code == 422


def test_mood_upsert_and_summary(client):
    user = register_user(client, nickname="Moody")
    headers = auth_headers(user["access_token"])
    first = client.post("/mood", headers=headers, json={"mood": "low"})
    assert first.status_code == 200
    assert first.json()["mood"] == "low"
    assert first.json()["date"] == date.today().isoformat()
    second = client.post("/mood", headers=headers, json={"mood": "happy"})
    assert second.status_code == 200

    with SessionLocal() as db:
        rows = db.scalars(select(MoodCheckin)).all()
        assert len(rows) == 1
        assert rows[0].mood == "happy"

    summary = client.get("/progress/summary", headers=headers).json()
    assert summary["mood_today"] == "happy"
    assert client.post("/mood", headers=headers, json={"mood": "sleepy"}).status_code == 422


def test_progress_summary_and_charts_after_activity(client):
    user = register_user(client, nickname="Progress")
    headers = auth_headers(user["access_token"])
    client.post("/assessments", headers=headers, json={"answers": QUIZ_ANSWERS})
    client.get("/challenges/today", headers=headers)
    client.post("/challenges/1/start", headers=headers, json={"fear_before": 5})
    client.post("/challenges/1/complete", headers=headers, json={"fear_after": 3})
    client.post("/mood", headers=headers, json={"mood": "calm"})

    summary = client.get("/progress/summary", headers=headers).json()
    assert summary["nickname"] == "Progress"
    assert summary["streak"]["current"] == 1
    assert summary["streak"]["longest"] == 1
    assert summary["streak"]["freeze_available"] is True
    assert summary["total_points"] == 15
    assert summary["challenges_completed"] == 1
    assert summary["total_challenges"] == 30
    assert summary["current_level"] == 1
    assert summary["mood_today"] == "calm"
    assert summary["average_fear_drop"] == 2.0
    assert summary["latest_assessment"]["total"] == 12
    assert summary["confidence_gain"] is None  # only one quiz so far
    assert summary["quiz_due"] is False
    assert summary["next_challenge"]["id"] == 2
    assert summary["next_challenge"]["day"] == 2

    charts = client.get("/progress/charts", headers=headers).json()
    assert charts["mood"] == [{"date": date.today().isoformat(), "mood": "calm", "value": 4}]
    assert len(charts["confidence"]) == 1
    assert charts["confidence"][0]["total"] == 12
    assert charts["confidence"][0]["speaking"] == 2
    assert len(charts["activity"]) == 14
    assert charts["activity"][-1] == {"date": date.today().isoformat(), "completed": 1}
    assert charts["fear"] == [
        {
            "date": date.today().isoformat(),
            "title": "Write three lines about how you feel",
            "before": 5,
            "after": 3,
        }
    ]
    assert charts["completed_total"] == 1

    assert client.get("/progress/summary").status_code == 401


def test_quiz_due_after_interval_and_confidence_gain(client):
    user = register_user(client, nickname="Weekly", language="hinglish")
    headers = auth_headers(user["access_token"])
    client.post("/assessments", headers=headers, json={"answers": QUIZ_ANSWERS})
    later_score = {"speaking": 4, "family": 4, "social": 3, "saying_no": 3, "exam_pressure": 3}
    client.post("/assessments", headers=headers, json={"answers": later_score})

    with SessionLocal() as db:
        db_user = db.scalar(select(User).where(User.nickname == "Weekly"))
        assert db_user is not None
        today_summary = progress_service.summary(db, db_user, today=date.today())
        assert today_summary["quiz_due"] is False
        assert today_summary["confidence_gain"] == 5  # 17 - 12
        due_summary = progress_service.summary(db, db_user, today=date.today() + timedelta(days=7))
        assert due_summary["quiz_due"] is True
        # Localized next challenge title follows the user's language.
        assert db.scalar(select(func.count()).select_from(Assessment)) == 2


def test_account_delete_removes_all_user_data(client):
    user = register_user(client, nickname="Erase", pin="4321")
    headers = auth_headers(user["access_token"])
    client.post("/assessments", headers=headers, json={"answers": QUIZ_ANSWERS})
    client.post("/journal", headers=headers, json={"text": "Private note.", "mood": "calm"})
    client.post("/mood", headers=headers, json={"mood": "neutral"})
    client.post("/reframes", headers=headers, json={"negative_thought": "a", "evidence": "b", "balanced": "c"})
    client.post("/calm/gratitude", headers=headers, json={"items": ["tea"]})
    sid = client.post(
        "/roleplay/start", headers=headers, json={"scenario_id": "introduce_yourself", "difficulty": "easy"}
    ).json()["session_id"]
    client.post("/roleplay/end", headers=headers, json={"session_id": sid})
    client.post(f"/roleplay/{sid}/save", headers=headers)
    client.get("/challenges/today", headers=headers)

    exported = client.get("/me/export", headers=headers).json()
    assert exported["journal_entries"][0]["text"] == "Private note."
    assert exported["gratitude_notes"][0]["items"] == ["tea"]
    assert len(exported["roleplay_sessions"]) == 1
    assert exported["roleplay_sessions"][0]["feedback"]["summary"]
    assert len(exported["challenges"]) == 1
    assert "feedback_json" not in str(exported)
    assert "text_encrypted" not in str(exported)

    assert client.request("DELETE", "/me", headers=headers, json={"pin": "4321"}).status_code == 204
    with SessionLocal() as db:
        for model in (User, Assessment, JournalEntry, MoodCheckin, Reframe, RoleplaySession, UserChallenge):
            assert db.scalar(select(func.count()).select_from(model)) == 0
        # Challenge catalogue stays intact.
        assert db.scalar(select(func.count()).select_from(__import__("app.models", fromlist=["Challenge"]).Challenge)) == 30


def test_api_copy_avoids_clinical_words(client):
    banned = ("patient", "disorder", "diagnosis")
    user = register_user(client, nickname="Words", language="en")
    headers = auth_headers(user["access_token"])
    payloads = [
        client.get("/challenges/today", headers=headers).json(),
        client.get("/challenges/history", headers=headers).json(),
        client.get("/roleplay/scenarios", headers=headers).json(),
        client.get("/reframes", headers=headers).json(),
        client.get("/quiz/questions", headers=headers).json(),
        client.post("/safety/check", headers=headers, json={"text": "I want to die"}).json(),
        client.post("/safety/check", headers=headers, json={"text": "I feel hopeless"}).json(),
    ]
    text = str(payloads).lower()
    for word in banned:
        assert word not in text, f"Clinical word {word!r} found in user-facing copy"
