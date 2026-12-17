"""Progress summary and chart data for the dashboard."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.models import Assessment, MoodCheckin, Streak, User, UserChallenge
from app.services import challenge_service, streak_service
from app.services.data_loader import challenges_data

MOOD_VALUES = {"happy": 5, "calm": 4, "neutral": 3, "low": 2, "stressed": 1}
MOOD_DAYS = 30
ACTIVITY_DAYS = 14


def effective_mood_streak(streak: Streak | None, today: date) -> int:
    return streak_service.effective_streak(streak, today)


def _assessment_dict(a: Assessment) -> dict[str, Any]:
    return {
        "id": a.id,
        "date": a.date,
        "speaking": a.speaking,
        "family": a.family,
        "social": a.social,
        "saying_no": a.saying_no,
        "exam_pressure": a.exam_pressure,
        "total": a.total,
    }


def summary(db: Session, user: User, today: date | None = None) -> dict[str, Any]:
    today = today or date.today()
    settings = get_settings()

    streak = db.get(Streak, user.id)
    completed_rows = list(
        db.scalars(
            select(UserChallenge)
            .options(joinedload(UserChallenge.challenge))
            .where(UserChallenge.user_id == user.id, UserChallenge.status == "completed")
            .order_by(UserChallenge.assigned_date, UserChallenge.id)
        ).all()
    )
    assessments = list(
        db.scalars(
            select(Assessment).where(Assessment.user_id == user.id).order_by(Assessment.date, Assessment.id)
        ).all()
    )
    latest = assessments[-1] if assessments else None
    baseline = assessments[0] if assessments else None
    quiz_due = latest is None or (today - latest.date).days >= settings.weekly_quiz_interval_days

    drops = [
        uc.fear_before - uc.fear_after
        for uc in completed_rows
        if uc.fear_before is not None and uc.fear_after is not None
    ]
    average_fear_drop = round(sum(drops) / len(drops), 1) if drops else None

    mood_row = db.scalar(
        select(MoodCheckin).where(MoodCheckin.user_id == user.id, MoodCheckin.date == today)
    )
    next_challenge = challenge_service._next_unhandled(db, user.id)
    current_level = next_challenge.level if next_challenge is not None else 5

    return {
        "nickname": user.nickname,
        "language": user.language,
        "streak": streak_service.streak_dict(streak, today),
        "total_points": streak.total_points if streak else 0,
        "challenges_completed": len(completed_rows),
        "total_challenges": len(challenges_data()),
        "current_level": current_level,
        "mood_today": mood_row.mood if mood_row is not None else None,
        "average_fear_drop": average_fear_drop,
        "latest_assessment": _assessment_dict(latest) if latest else None,
        "baseline_assessment": _assessment_dict(baseline) if baseline else None,
        "confidence_gain": (latest.total - baseline.total) if (latest and baseline and latest.id != baseline.id) else None,
        "quiz_due": quiz_due,
        "next_challenge": challenge_service.localize_challenge(next_challenge, user.language)
        if next_challenge is not None
        else None,
    }


def charts(db: Session, user: User, today: date | None = None) -> dict[str, Any]:
    today = today or date.today()

    mood_start = today - timedelta(days=MOOD_DAYS - 1)
    mood_rows = list(
        db.scalars(
            select(MoodCheckin)
            .where(MoodCheckin.user_id == user.id, MoodCheckin.date >= mood_start, MoodCheckin.date <= today)
            .order_by(MoodCheckin.date)
        ).all()
    )
    mood_series = [
        {"date": row.date.isoformat(), "mood": row.mood, "value": MOOD_VALUES.get(row.mood, 3)} for row in mood_rows
    ]

    assessments = list(
        db.scalars(
            select(Assessment).where(Assessment.user_id == user.id).order_by(Assessment.date, Assessment.id)
        ).all()
    )
    confidence_series = [
        {
            "date": a.date.isoformat(),
            "total": a.total,
            "speaking": a.speaking,
            "family": a.family,
            "social": a.social,
            "saying_no": a.saying_no,
            "exam_pressure": a.exam_pressure,
        }
        for a in assessments
    ]

    activity_start = today - timedelta(days=ACTIVITY_DAYS - 1)
    completed_rows = list(
        db.scalars(
            select(UserChallenge)
            .options(joinedload(UserChallenge.challenge))
            .where(
                UserChallenge.user_id == user.id,
                UserChallenge.status == "completed",
                UserChallenge.assigned_date >= activity_start,
            )
            .order_by(UserChallenge.assigned_date, UserChallenge.id)
        ).all()
    )
    counts: dict[date, int] = {}
    for uc in completed_rows:
        counts[uc.assigned_date] = counts.get(uc.assigned_date, 0) + 1
    activity_series = []
    for offset in range(ACTIVITY_DAYS):
        day = activity_start + timedelta(days=offset)
        activity_series.append({"date": day.isoformat(), "completed": counts.get(day, 0)})

    all_completed = list(
        db.scalars(
            select(UserChallenge)
            .options(joinedload(UserChallenge.challenge))
            .where(UserChallenge.user_id == user.id, UserChallenge.status == "completed")
            .order_by(UserChallenge.assigned_date, UserChallenge.id)
        ).all()
    )
    fear_series = [
        {
            "date": uc.assigned_date.isoformat(),
            "title": challenge_service.localize_challenge(uc.challenge, user.language)["title"],
            "before": uc.fear_before,
            "after": uc.fear_after,
        }
        for uc in all_completed
        if uc.fear_before is not None and uc.fear_after is not None
    ]

    completed_total = db.scalar(
        select(func.count()).select_from(UserChallenge).where(
            UserChallenge.user_id == user.id, UserChallenge.status == "completed"
        )
    )

    return {
        "mood": mood_series,
        "confidence": confidence_series,
        "activity": activity_series,
        "fear": fear_series,
        "completed_total": int(completed_total or 0),
    }
