"""User helpers shared by routers: profile output and full data export."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Assessment,
    DailyLift,
    FamilyCheckin,
    GratitudeNote,
    JournalEntry,
    MoodCheckin,
    Reframe,
    RoleplaySession,
    SafetyEvent,
    Streak,
    User,
    UserChallenge,
)
from app.security import decrypt_text
from app.services import challenge_service, streak_service


def iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def user_out(db: Session, user: User) -> dict[str, Any]:
    has_assessment = (
        db.scalar(select(Assessment.id).where(Assessment.user_id == user.id).limit(1)) is not None
    )
    return {**user.public_dict(), "onboarding_complete": has_assessment}


def export_user(db: Session, user: User) -> dict[str, Any]:
    """All data for one user, with encrypted fields decrypted for the owner."""
    today = date.today()
    assessments = db.scalars(
        select(Assessment).where(Assessment.user_id == user.id).order_by(Assessment.date, Assessment.id)
    ).all()
    user_challenges = db.scalars(
        select(UserChallenge)
        .options(joinedload(UserChallenge.challenge))
        .where(UserChallenge.user_id == user.id)
        .order_by(UserChallenge.assigned_date, UserChallenge.id)
    ).all()
    journal_entries = db.scalars(
        select(JournalEntry)
        .where(JournalEntry.user_id == user.id)
        .order_by(JournalEntry.created_at, JournalEntry.id)
    ).all()
    reframes = db.scalars(
        select(Reframe).where(Reframe.user_id == user.id).order_by(Reframe.created_at, Reframe.id)
    ).all()
    roleplay_sessions = db.scalars(
        select(RoleplaySession)
        .where(RoleplaySession.user_id == user.id)
        .order_by(RoleplaySession.started_at, RoleplaySession.id)
    ).all()
    gratitude_notes = db.scalars(
        select(GratitudeNote).where(GratitudeNote.user_id == user.id).order_by(GratitudeNote.date)
    ).all()
    mood_checkins = db.scalars(
        select(MoodCheckin).where(MoodCheckin.user_id == user.id).order_by(MoodCheckin.date)
    ).all()
    safety_events = db.scalars(
        select(SafetyEvent).where(SafetyEvent.user_id == user.id).order_by(SafetyEvent.created_at, SafetyEvent.id)
    ).all()
    streak = db.get(Streak, user.id)
    family_checkins = db.scalars(
        select(FamilyCheckin).where(FamilyCheckin.user_id == user.id).order_by(FamilyCheckin.date)
    ).all()
    daily_lifts = db.scalars(
        select(DailyLift).where(DailyLift.user_id == user.id).order_by(DailyLift.date)
    ).all()

    return {
        "exported_at": datetime.now(UTC).isoformat(),
        "format_version": 1,
        "user": {
            "id": user.id,
            "nickname": user.nickname,
            "language": user.language,
            "goals": list(user.goals or []),
            "created_at": iso(user.created_at),
        },
        "assessments": [
            {
                "id": a.id,
                "date": a.date.isoformat(),
                "speaking": a.speaking,
                "family": a.family,
                "social": a.social,
                "saying_no": a.saying_no,
                "exam_pressure": a.exam_pressure,
                "total": a.total,
            }
            for a in assessments
        ],
        "challenges": [
            {
                **challenge_service.uc_dict(uc, "en"),
                "assigned_date": uc.assigned_date.isoformat(),
                "completed_at": iso(uc.completed_at),
            }
            for uc in user_challenges
        ],
        "journal_entries": [
            {
                "id": entry.id,
                "created_at": iso(entry.created_at),
                "mood": entry.mood,
                "text": decrypt_text(entry.text_encrypted),
            }
            for entry in journal_entries
        ],
        "reframes": [
            {
                "id": r.id,
                "created_at": iso(r.created_at),
                "negative_thought": r.negative_thought,
                "evidence": r.evidence,
                "balanced": r.balanced,
            }
            for r in reframes
        ],
        "roleplay_sessions": [
            {
                "id": s.id,
                "scenario_id": s.scenario_id,
                "difficulty": s.difficulty,
                "started_at": iso(s.started_at),
                "saved": s.saved,
                "feedback": s.feedback_json,
            }
            for s in roleplay_sessions
            if s.saved
        ],
        "gratitude_notes": [
            {"id": g.id, "date": g.date.isoformat(), "items": json.loads(decrypt_text(g.items_encrypted))}
            for g in gratitude_notes
        ],
        "mood_checkins": [{"date": m.date.isoformat(), "mood": m.mood} for m in mood_checkins],
        "family_checkins": [
            {"date": c.date.isoformat(), "score": c.score, "top_area": c.top_area} for c in family_checkins
        ],
        "daily_lifts": [{"date": lift.date.isoformat(), "actions": list(lift.actions)} for lift in daily_lifts],
        "streak": streak_service.streak_dict(streak, today),
        "safety_events": [
            {"created_at": iso(e.created_at), "level": e.level, "source": e.source} for e in safety_events
        ],
    }
