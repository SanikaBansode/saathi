"""Family stress check-in and daily mood lift tests."""

from __future__ import annotations

from datetime import date, timedelta

from app.db import SessionLocal
from app.models import MoodCheckin
from tests.conftest import auth_headers, register_user

ALL_ONE = {"marks": 1, "compare": 1, "argue": 1, "money": 1}
ALL_FIVE = {"marks": 5, "compare": 5, "argue": 5, "money": 5}


def test_family_overview_is_localized(client):
    user = register_user(client, nickname="FamilyUser", language="hi")
    headers = auth_headers(user["access_token"])

    body = client.get("/family/overview", headers=headers).json()
    assert len(body["statements"]) == 4
    assert len(body["scripts"]) == 5
    assert body["today"] is None
    assert body["history"] == []
    assert any("\u0900" <= ch <= "\u097f" for ch in body["statements"][0]["text"])
    assert any("\u0900" <= ch <= "\u097f" for ch in body["scripts"][0]["title"])
    assert body["scripts"][0]["avoid"]

    english = client.get("/family/overview", headers=auth_headers(register_user(client, nickname="EngUser")["access_token"]))
    assert english.json()["statements"][0]["text"].startswith("Someone at home")
    assert client.get("/family/overview").status_code == 401


def test_family_checkin_scores_and_replaces_same_day(client):
    user = register_user(client, nickname="HomeStress")
    headers = auth_headers(user["access_token"])

    low = client.post("/family/checkin", headers=headers, json={"answers": ALL_ONE})
    assert low.status_code == 201
    assert low.json()["checkin"]["score"] == 4
    assert low.json()["checkin"]["band"] == "low"
    assert low.json()["checkin"]["date"] == date.today().isoformat()
    assert len(low.json()["tips"]) == 3

    high = client.post("/family/checkin", headers=headers, json={"answers": ALL_FIVE})
    assert high.status_code == 201
    assert high.json()["checkin"]["score"] == 20
    assert high.json()["checkin"]["band"] == "high"
    assert high.json()["checkin"]["top_area"] == "marks"

    overview = client.get("/family/overview", headers=headers).json()
    assert overview["today"]["score"] == 20
    assert len(overview["history"]) == 1

    exported = client.get("/me/export", headers=headers).json()
    assert exported["family_checkins"][0]["score"] == 20
    assert exported["family_checkins"][0]["top_area"] == "marks"


def test_family_checkin_validation(client):
    user = register_user(client, nickname="Checker")
    headers = auth_headers(user["access_token"])

    missing = client.post("/family/checkin", headers=headers, json={"answers": {"marks": 3}})
    assert missing.status_code == 422
    extra = client.post("/family/checkin", headers=headers, json={"answers": {**ALL_ONE, "sleep": 3}})
    assert extra.status_code == 422
    zero = client.post("/family/checkin", headers=headers, json={"answers": {**ALL_ONE, "marks": 0}})
    assert zero.status_code == 422
    six = client.post("/family/checkin", headers=headers, json={"answers": {**ALL_ONE, "marks": 6}})
    assert six.status_code == 422


def test_lift_today_save_and_replace(client):
    user = register_user(client, nickname="Lifter")
    headers = auth_headers(user["access_token"])

    body = client.get("/lift/today", headers=headers).json()
    assert len(body["suggested"]) == 3
    assert len(body["all_actions"]) == 9
    assert body["done"] == []
    assert body["gentle_note"] is False
    assert body["low_mood_days"] == 0
    assert body["date"] == date.today().isoformat()

    saved = client.post("/lift/today", headers=headers, json={"action_ids": ["walk", "walk", "music"]})
    assert saved.status_code == 200
    assert saved.json()["done"] == ["walk", "music"]

    again = client.get("/lift/today", headers=headers).json()
    assert again["done"] == ["walk", "music"]

    replaced = client.post("/lift/today", headers=headers, json={"action_ids": ["sleep"]})
    assert replaced.json()["done"] == ["sleep"]

    assert client.post("/lift/today", headers=headers, json={"action_ids": ["fly"]}).status_code == 422
    assert client.get("/lift/today").status_code == 401

    exported = client.get("/me/export", headers=headers).json()
    assert exported["daily_lifts"][0]["actions"] == ["sleep"]


def test_lift_gentle_note_after_three_low_days(client):
    user = register_user(client, nickname="LowDays")
    headers = auth_headers(user["access_token"])
    me = client.get("/me", headers=headers).json()

    with SessionLocal() as db:
        for offset in range(3):
            db.add(MoodCheckin(user_id=me["id"], date=date.today() - timedelta(days=offset), mood="low"))
        db.commit()

    body = client.get("/lift/today", headers=headers).json()
    assert body["low_mood_days"] == 3
    assert body["gentle_note"] is True

    # A gap breaks the run, so the gentle note stops.
    with SessionLocal() as db:
        row = db.query(MoodCheckin).filter(MoodCheckin.date == date.today() - timedelta(days=1)).one()
        row.mood = "calm"
        db.commit()
    after = client.get("/lift/today", headers=headers).json()
    assert after["low_mood_days"] == 1
    assert after["gentle_note"] is False
