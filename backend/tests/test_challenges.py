"""Challenge engine, adaptive variants, skip-ahead and streak tests."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import User, UserChallenge
from app.services import challenge_service, streak_service
from tests.conftest import auth_headers, register_user

DAY0 = date(2026, 1, 5)  # a Monday
DAY0_NEXT_WEEK = date(2026, 1, 12)


def _user_in_db(nickname: str) -> User:
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.nickname == nickname))
        assert user is not None
        return user


def _complete(db, user: User, day: date, challenge_id: int, fear_before: int = 5, fear_after: int = 3) -> dict:
    challenge_service.get_today(db, user, today=day)
    challenge_service.start_challenge(db, user, challenge_id, fear_before, today=day)
    return challenge_service.complete_challenge(db, user, challenge_id, fear_after, None, today=day)


def test_today_and_complete_flow_via_api(client):
    user = register_user(client, nickname="Walker")
    headers = auth_headers(user["access_token"])

    first = client.get("/challenges/today", headers=headers)
    assert first.status_code == 200
    body = first.json()
    assert body["challenge"]["challenge"]["id"] == 1
    assert body["challenge"]["challenge"]["day"] == 1
    assert body["challenge"]["challenge"]["level"] == 1
    assert body["challenge"]["status"] == "assigned"
    assert body["skip_offer"] is False

    second = client.get("/challenges/today", headers=headers).json()
    assert second["challenge"]["id"] == body["challenge"]["id"]

    start = client.post("/challenges/1/start", headers=headers, json={"fear_before": 5})
    assert start.status_code == 200
    started = start.json()["challenge"]
    assert started["status"] == "active"
    assert started["fear_before"] == 5
    assert start.json()["easier_suggestion"] is None

    done = client.post("/challenges/1/complete", headers=headers, json={"fear_after": 3, "note": "It went okay."})
    assert done.status_code == 200
    result = done.json()
    assert result["challenge"]["status"] == "completed"
    assert result["challenge"]["fear_after"] == 3
    assert result["challenge"]["note"] == "It went okay."
    assert result["points_awarded"] == 15  # 10 base + 5 for fear drop
    assert result["total_points"] == 15
    assert result["streak"]["current"] == 1
    assert result["streak"]["longest"] == 1

    # One completion per day.
    assert client.post("/challenges/1/complete", headers=headers, json={"fear_after": 2}).status_code == 409
    assert client.post("/challenges/1/start", headers=headers, json={"fear_before": 2}).status_code == 409

    history = client.get("/challenges/history", headers=headers).json()
    assert len(history) == 1
    assert history[0]["status"] == "completed"


def test_complete_without_start_and_wrong_challenge(client):
    user = register_user(client, nickname="Runner")
    headers = auth_headers(user["access_token"])
    client.get("/challenges/today", headers=headers)
    too_early = client.post("/challenges/1/complete", headers=headers, json={"fear_after": 3})
    assert too_early.status_code == 400
    wrong = client.post("/challenges/2/start", headers=headers, json={"fear_before": 5})
    assert wrong.status_code == 400
    assert client.post("/challenges/1/start", headers=headers, json={"fear_before": 11}).status_code == 422
    assert client.post("/challenges/1/start", headers=headers, json={"fear_before": 0}).status_code == 422
    assert client.get("/challenges/today").status_code == 401


def test_no_bonus_when_fear_does_not_drop(client):
    user = register_user(client, nickname="Steady")
    headers = auth_headers(user["access_token"])
    client.get("/challenges/today", headers=headers)
    client.post("/challenges/1/start", headers=headers, json={"fear_before": 4})
    done = client.post("/challenges/1/complete", headers=headers, json={"fear_after": 4})
    assert done.json()["points_awarded"] == 10
    user2 = register_user(client, nickname="Brave")
    headers2 = auth_headers(user2["access_token"])
    client.get("/challenges/today", headers=headers2)
    client.post("/challenges/1/start", headers=headers2, json={"fear_before": 8, "use_easier": True})
    done2 = client.post("/challenges/1/complete", headers=headers2, json={"fear_after": 2})
    assert done2.json()["points_awarded"] == 15


def test_easier_suggestion_and_swap(client):
    register_user(client, nickname="Gentle")
    user = _user_in_db("Gentle")
    with SessionLocal() as db:
        _complete(db, user, DAY0, 1, 6, 4)
        _complete(db, user, DAY0 + timedelta(days=1), 2, 6, 4)
        _complete(db, user, DAY0 + timedelta(days=2), 3, 6, 4)
        day = DAY0 + timedelta(days=3)
        today = challenge_service.get_today(db, user, today=day)
        assert today["challenge"]["challenge"]["id"] == 4
        # Challenge 4 has easier_id 1 (an earlier challenge, repeated as a gentler variant).
        started = challenge_service.start_challenge(db, user, 4, fear_before=9, today=day)
        assert started["challenge"]["challenge"]["id"] == 4
        assert started["easier_suggestion"] is not None
        assert started["easier_suggestion"]["id"] == 1

        swapped = challenge_service.start_challenge(db, user, 4, fear_before=9, use_easier=True, today=day)
        assert swapped["challenge"]["challenge"]["id"] == 1
        assert swapped["challenge"]["status"] == "active"
        assert swapped["challenge"]["fear_before"] == 9

        rows = db.scalars(
            select(UserChallenge).where(
                UserChallenge.user_id == user.id, UserChallenge.assigned_date == day
            )
        ).all()
        by_challenge = {row.challenge_id: row.status for row in rows}
        assert by_challenge[4] == "skipped"
        assert by_challenge[1] == "active"

        done = challenge_service.complete_challenge(db, user, 1, fear_after=5, today=day)
        assert done["challenge"]["challenge"]["id"] == 1
        assert done["points_awarded"] == 15

        # Next day the skipped target is not offered again; the next unhandled challenge is day 5.
        nxt = challenge_service.get_today(db, user, today=day + timedelta(days=1))
        assert nxt["challenge"]["challenge"]["id"] == 5


def test_skip_ahead_flow(client):
    register_user(client, nickname="Skipper")
    user = _user_in_db("Skipper")
    with SessionLocal() as db:
        _complete(db, user, DAY0, 1, 6, 2)
        _complete(db, user, DAY0 + timedelta(days=1), 2, 6, 3)
        # Fewer than 3 completions: no skip offer.
        before_three = challenge_service.get_today(db, user, today=DAY0 + timedelta(days=2))
        assert before_three["challenge"]["challenge"]["id"] == 3
        assert before_three["skip_offer"] is False

        _complete(db, user, DAY0 + timedelta(days=2), 3, 5, 1)
        today = DAY0 + timedelta(days=3)
        offered = challenge_service.get_today(db, user, today=today)
        assert offered["challenge"]["challenge"]["id"] == 4
        assert offered["skip_offer"] is True
        # Day 4 is level 1; the first later unhandled challenge at level 2+ is day 7.
        assert offered["skip_suggestion"]["id"] == 7
        assert offered["skip_suggestion"]["level"] == 2
        assert offered["skip_suggestion"]["day"] > offered["challenge"]["challenge"]["day"]

        accepted = challenge_service.get_today(db, user, today=today, accept_skip=True)
        assert accepted["message"] == "skip_accepted"
        assert accepted["challenge"]["challenge"]["id"] == 7
        assert accepted["challenge"]["status"] == "assigned"
        assert accepted["skip_offer"] is False

        rows = db.scalars(select(UserChallenge).where(UserChallenge.user_id == user.id)).all()
        skipped = sorted(row.challenge_id for row in rows if row.status == "skipped")
        assert skipped == [4, 5, 6]

        # The accepted target still follows the normal start -> complete flow.
        started = challenge_service.start_challenge(db, user, 7, fear_before=6, today=today)
        assert started["challenge"]["status"] == "active"
        completed = challenge_service.complete_challenge(db, user, 7, fear_after=4, today=today)
        assert completed["challenge"]["challenge"]["id"] == 7

        next_day = challenge_service.get_today(db, user, today=today + timedelta(days=1))
        assert next_day["challenge"]["challenge"]["id"] == 8
        # Skipped challenges do not return as today's target.
        assert next_day["challenge"]["challenge"]["id"] not in skipped


def test_skip_not_offered_when_fear_stays_high(client):
    register_user(client, nickname="Careful")
    user = _user_in_db("Careful")
    with SessionLocal() as db:
        _complete(db, user, DAY0, 1, 7, 5)
        _complete(db, user, DAY0 + timedelta(days=1), 2, 7, 4)
        _complete(db, user, DAY0 + timedelta(days=2), 3, 7, 4)
        today = challenge_service.get_today(db, user, today=DAY0 + timedelta(days=3))
        assert today["challenge"]["challenge"]["id"] == 4
        assert today["skip_offer"] is False
        assert today["skip_suggestion"] is None
        # accept_skip without an offer does nothing.
        still = challenge_service.get_today(db, user, today=DAY0 + timedelta(days=3), accept_skip=True)
        assert still["challenge"]["challenge"]["id"] == 4
        assert still["message"] is None


def test_all_challenges_done(client):
    register_user(client, nickname="Finisher")
    user = _user_in_db("Finisher")
    with SessionLocal() as db:
        # Mark every challenge as completed directly so the last day has nothing left.
        day = date(2025, 1, 1)
        for cid in range(1, 31):
            db.add(
                UserChallenge(
                    user_id=user.id,
                    challenge_id=cid,
                    assigned_date=day + timedelta(days=cid),
                    status="completed",
                    fear_before=5,
                    fear_after=4,
                )
            )
        db.commit()
        out = challenge_service.get_today(db, user, today=DAY0)
        assert out["challenge"] is None
        assert out["message"] == "all_done"
        with pytest.raises(HTTPException) as excinfo:
            challenge_service.start_challenge(db, user, 1, 5, today=DAY0)
        assert excinfo.value.status_code == 400


def test_streak_rules_same_day_gap_and_freeze():
    with SessionLocal() as db:
        user = User(nickname="Streaky", pin_hash="x", language="en", goals=[])
        db.add(user)
        db.commit()
        db.refresh(user)

        s = streak_service.record_activity(db, user.id, DAY0, points=10)
        assert (s.current_streak, s.longest_streak, s.total_points) == (1, 1, 10)
        # Same day: no streak change, points still add.
        s = streak_service.record_activity(db, user.id, DAY0, points=5)
        assert (s.current_streak, s.total_points) == (1, 15)
        # Gap 1.
        s = streak_service.record_activity(db, user.id, DAY0 + timedelta(days=1), points=10)
        assert s.current_streak == 2
        assert streak_service.effective_streak(s, DAY0 + timedelta(days=2)) == 2
        # Gap 2: freezes yesterday, uses the weekly freeze.
        s = streak_service.record_activity(db, user.id, DAY0 + timedelta(days=3), points=10)
        assert s.current_streak == 3
        assert s.freeze_used_week == streak_service.iso_week_key(DAY0 + timedelta(days=3))
        assert streak_service.freeze_available(s, DAY0 + timedelta(days=3)) is False
        # Gap 2 again in the same week: no freeze left, reset to 1.
        s = streak_service.record_activity(db, user.id, DAY0 + timedelta(days=5), points=0)
        assert s.current_streak == 1
        assert s.freeze_used_week == streak_service.iso_week_key(DAY0 + timedelta(days=3))
        # Build a run, then a gap of 3 days resets.
        for offset in (6, 7, 8):
            s = streak_service.record_activity(db, user.id, DAY0 + timedelta(days=offset), points=0)
        assert s.current_streak == 4
        assert s.longest_streak == 4
        s = streak_service.record_activity(db, user.id, DAY0 + timedelta(days=12), points=0)
        assert s.current_streak == 1
        assert s.longest_streak == 4
        assert s.total_points == 35


def test_effective_streak_expires_after_missed_days():
    with SessionLocal() as db:
        user = User(nickname="Lapsed", pin_hash="x", language="en", goals=[])
        db.add(user)
        db.commit()
        db.refresh(user)
        s = streak_service.record_activity(db, user.id, DAY0, points=0)
        s = streak_service.record_activity(db, user.id, DAY0 + timedelta(days=1), points=0)
        assert s.current_streak == 2
        # 2 days later: freeze is still unused in the new ISO week, so the streak is alive.
        assert streak_service.effective_streak(s, DAY0 + timedelta(days=3)) == 2
        # 3 days later: expired.
        assert streak_service.effective_streak(s, DAY0 + timedelta(days=4)) == 0
        # Using the freeze in that week changes when it was used; next week's gap 2 works again.
        used = streak_service.record_activity(db, user.id, DAY0 + timedelta(days=3), points=0)
        assert used.current_streak == 3
        assert used.freeze_used_week == streak_service.iso_week_key(DAY0 + timedelta(days=3))
        assert streak_service.effective_streak(used, DAY0 + timedelta(days=5)) == 0


def test_challenge_rows_seeded_from_json():
    with SessionLocal() as db:
        count = db.scalar(select(func.count()).select_from(__import__("app.models", fromlist=["Challenge"]).Challenge))
        assert count == 30
