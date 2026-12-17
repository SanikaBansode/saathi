"""Graded-exposure challenge engine.

Rules in short:
- One target challenge per day. `/today` assigns the next unhandled challenge on first call.
- Handled = completed or skipped. Skipped challenges do not come back.
- Fear rating before (1-10) starts the challenge. Fear 8+ offers an easier variant when available.
  An easier variant can be a repeat of an earlier challenge. Choosing it marks today's target skipped.
- Completing the target earns challenge points, plus 5 bonus points when fear_after < fear_before.
- One completion per day.
- Skip-ahead: if the last 3 completed challenges all had fear_after <= 3, the student may skip to a
  later challenge that is at least one level higher. The skipped challenges count as handled.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Challenge, User, UserChallenge
from app.models.user import utcnow
from app.services import streak_service
from app.services.data_loader import loc

MANAGEABLE_FEAR_AFTER = 3
EASIER_FEAR_THRESHOLD = 8
FEAR_DROP_BONUS = 5
RECENT_FOR_SKIP_CHECK = 3


def _http_error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def localize_challenge(challenge: Challenge, lang: str) -> dict[str, Any]:
    title = loc({"en": challenge.title, "hi": challenge.title_hi, "hinglish": challenge.title_hinglish}, lang)
    description = loc(
        {"en": challenge.description, "hi": challenge.description_hi, "hinglish": challenge.description_hinglish},
        lang,
    )
    return {
        "id": challenge.id,
        "day": challenge.day,
        "level": challenge.level,
        "category": challenge.category,
        "title": title,
        "description": description,
        "points": challenge.points,
        "easier_id": challenge.easier_id,
    }


def uc_dict(uc: UserChallenge, lang: str) -> dict[str, Any]:
    return {
        "id": uc.id,
        "challenge_id": uc.challenge_id,
        "challenge": localize_challenge(uc.challenge, lang),
        "assigned_date": uc.assigned_date,
        "status": uc.status,
        "fear_before": uc.fear_before,
        "fear_after": uc.fear_after,
        "note": uc.note,
        "completed_at": uc.completed_at,
    }


def _uc_query():
    return select(UserChallenge).options(joinedload(UserChallenge.challenge))


def _today_rows(db: Session, user_id: int, today: date) -> list[UserChallenge]:
    return list(
        db.scalars(
            _uc_query()
            .where(UserChallenge.user_id == user_id, UserChallenge.assigned_date == today)
            .order_by(UserChallenge.id)
        ).all()
    )


def _current_today_uc(db: Session, user_id: int, today: date) -> UserChallenge | None:
    """Today's active or completed challenge, else today's latest row (assigned or skipped)."""
    rows = _today_rows(db, user_id, today)
    for row in rows:
        if row.status in ("active", "completed"):
            return row
    return rows[-1] if rows else None


def _handled_ids(db: Session, user_id: int) -> set[int]:
    rows = db.execute(
        select(UserChallenge.challenge_id).where(
            UserChallenge.user_id == user_id, UserChallenge.status.in_(("completed", "skipped"))
        )
    ).all()
    return {row[0] for row in rows}


def _next_unhandled(db: Session, user_id: int) -> Challenge | None:
    handled = _handled_ids(db, user_id)
    challenges = list(db.scalars(select(Challenge).order_by(Challenge.day)).all())
    for challenge in challenges:
        if challenge.id not in handled:
            return challenge
    return None


def _find_skip_target(db: Session, user_id: int, current: Challenge) -> Challenge | None:
    handled = _handled_ids(db, user_id)
    candidates = list(
        db.scalars(
            select(Challenge)
            .where(Challenge.day > current.day, Challenge.level >= current.level + 1)
            .order_by(Challenge.day)
        ).all()
    )
    for candidate in candidates:
        if candidate.id not in handled:
            return candidate
    return None


def _skip_offer_for(db: Session, user_id: int, current: Challenge) -> Challenge | None:
    recent = list(
        db.scalars(
            _uc_query()
            .where(UserChallenge.user_id == user_id, UserChallenge.status == "completed")
            .order_by(UserChallenge.completed_at.desc(), UserChallenge.id.desc())
            .limit(RECENT_FOR_SKIP_CHECK)
        ).all()
    )
    if len(recent) < RECENT_FOR_SKIP_CHECK:
        return None
    for uc in recent:
        if uc.fear_after is None or uc.fear_after > MANAGEABLE_FEAR_AFTER:
            return None
    # The 3 recent completions must include meaningful progress: the current target must be later
    # than them, and a higher-level challenge must exist after the current target.
    latest_completed_day = max(uc.challenge.day for uc in recent)
    if current.day <= latest_completed_day:
        return None
    return _find_skip_target(db, user_id, current)


def _ensure_today_uc(db: Session, user_id: int, today: date) -> UserChallenge | None:
    uc = _current_today_uc(db, user_id, today)
    if uc is not None:
        return uc
    next_challenge = _next_unhandled(db, user_id)
    if next_challenge is None:
        return None
    uc = UserChallenge(
        user_id=user_id, challenge_id=next_challenge.id, assigned_date=today, status="assigned"
    )
    db.add(uc)
    db.commit()
    db.refresh(uc)
    return db.scalar(_uc_query().where(UserChallenge.id == uc.id))


def _skip_intermediate(db: Session, user_id: int, today: date, target: Challenge, include_active: UserChallenge | None) -> None:
    """Mark today's unfinished challenge and unhandled challenges before `target` as skipped."""
    handled = _handled_ids(db, user_id)
    if include_active is not None and include_active.status in ("assigned", "active"):
        include_active.status = "skipped"
    challenges = list(db.scalars(select(Challenge).where(Challenge.day < target.day).order_by(Challenge.day)).all())
    for challenge in challenges:
        if challenge.id in handled or challenge.id == target.id:
            continue
        if include_active is not None and challenge.id == include_active.challenge_id:
            continue
        already_today = db.scalar(
            select(UserChallenge).where(
                UserChallenge.user_id == user_id,
                UserChallenge.challenge_id == challenge.id,
                UserChallenge.assigned_date == today,
            )
        )
        if already_today is not None:
            continue
        db.add(
            UserChallenge(
                user_id=user_id, challenge_id=challenge.id, assigned_date=today, status="skipped"
            )
        )
    db.flush()


def get_today(db: Session, user: User, today: date | None = None, accept_skip: bool = False) -> dict[str, Any]:
    today = today or date.today()
    lang = user.language
    uc = _ensure_today_uc(db, user.id, today)
    if uc is None:
        return {"challenge": None, "easier_suggestion": None, "skip_offer": False, "skip_suggestion": None,
                "message": "all_done"}

    if uc.status == "completed":
        return {"challenge": uc_dict(uc, lang), "easier_suggestion": None, "skip_offer": False,
                "skip_suggestion": None, "message": None}

    skip_target = _skip_offer_for(db, user.id, uc.challenge)
    message: str | None = None

    if accept_skip and skip_target is not None:
        _skip_intermediate(db, user.id, today, skip_target, uc)
        existing = db.scalar(
            select(UserChallenge).where(
                UserChallenge.user_id == user.id,
                UserChallenge.challenge_id == skip_target.id,
                UserChallenge.assigned_date == today,
            )
        )
        if existing is None:
            existing = UserChallenge(
                user_id=user.id, challenge_id=skip_target.id, assigned_date=today, status="assigned"
            )
            db.add(existing)
        else:
            existing.status = "assigned"
        db.commit()
        uc = db.scalar(_uc_query().where(UserChallenge.id == existing.id))
        skip_target = None
        message = "skip_accepted"

    return {
        "challenge": uc_dict(uc, lang),
        "easier_suggestion": None,
        "skip_offer": skip_target is not None,
        "skip_suggestion": localize_challenge(skip_target, lang) if skip_target is not None else None,
        "message": message,
    }


def _get_challenge(db: Session, challenge_id: int) -> Challenge:
    challenge = db.get(Challenge, challenge_id)
    if challenge is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "Challenge not found.")
    return challenge


def _get_uc(db: Session, uc_id: int) -> UserChallenge:
    uc = db.scalar(_uc_query().where(UserChallenge.id == uc_id))
    if uc is None:
        raise _http_error(status.HTTP_404_NOT_FOUND, "Challenge not found.")
    return uc


def start_challenge(
    db: Session,
    user: User,
    challenge_id: int,
    fear_before: int,
    use_easier: bool = False,
    today: date | None = None,
) -> dict[str, Any]:
    today = today or date.today()
    lang = user.language
    chosen = _get_challenge(db, challenge_id)
    uc = _current_today_uc(db, user.id, today)

    if uc is not None and uc.status == "completed":
        raise _http_error(status.HTTP_409_CONFLICT, "You already completed today's challenge. Come back tomorrow.")

    if uc is None:
        next_unhandled = _next_unhandled(db, user.id)
        if next_unhandled is None:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "No challenges left to start.")
        allowed = {next_unhandled.id, next_unhandled.easier_id}
        if chosen.id not in allowed:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "This challenge is not today's challenge.")
        uc = UserChallenge(user_id=user.id, challenge_id=chosen.id, assigned_date=today, status="assigned")
        db.add(uc)
        db.flush()
    elif uc.challenge_id != chosen.id:
        target = uc.challenge
        allowed = {target.id}
        if target.easier_id is not None:
            allowed.add(target.easier_id)
        if chosen.id not in allowed:
            raise _http_error(status.HTTP_400_BAD_REQUEST, "This challenge is not today's challenge.")
        # Student chose the easier variant: mark today's target skipped and assign the variant.
        uc.status = "skipped"
        uc = UserChallenge(user_id=user.id, challenge_id=chosen.id, assigned_date=today, status="assigned")
        db.add(uc)
        db.flush()

    # `use_easier=true` swaps today's target for its easier variant, if one exists.
    if use_easier and chosen.id == uc.challenge_id and uc.challenge.easier_id is not None:
        easier_id = uc.challenge.easier_id
        if easier_id != uc.challenge_id:
            uc.status = "skipped"
            uc = UserChallenge(user_id=user.id, challenge_id=easier_id, assigned_date=today, status="assigned")
            db.add(uc)
            db.flush()

    uc.status = "active"
    uc.fear_before = fear_before
    db.commit()
    uc = _get_uc(db, uc.id)

    suggestion: Challenge | None = None
    if fear_before >= EASIER_FEAR_THRESHOLD and uc.challenge.easier_id is not None:
        suggestion = _get_challenge(db, uc.challenge.easier_id)

    return {
        "challenge": uc_dict(uc, lang),
        "easier_suggestion": localize_challenge(suggestion, lang) if suggestion is not None else None,
        "message": None,
    }


def complete_challenge(
    db: Session,
    user: User,
    challenge_id: int,
    fear_after: int,
    note: str | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    today = today or date.today()
    lang = user.language
    uc = _current_today_uc(db, user.id, today)

    if uc is not None and uc.status == "completed":
        raise _http_error(status.HTTP_409_CONFLICT, "You already completed today's challenge. Come back tomorrow.")
    if uc is None or uc.challenge_id != challenge_id:
        raise _http_error(status.HTTP_400_BAD_REQUEST, "This challenge is not today's challenge.")
    if uc.status != "active":
        raise _http_error(status.HTTP_400_BAD_REQUEST, "Start the challenge before completing it.")

    bonus = FEAR_DROP_BONUS if (uc.fear_before is not None and fear_after < uc.fear_before) else 0
    points_awarded = uc.challenge.points + bonus
    uc.status = "completed"
    uc.fear_after = fear_after
    uc.note = note.strip() if note and note.strip() else None
    uc.completed_at = utcnow()
    db.commit()

    streak = streak_service.record_activity(db, user.id, today, points=points_awarded)
    uc = _get_uc(db, uc.id)
    return {
        "challenge": uc_dict(uc, lang),
        "points_awarded": points_awarded,
        "total_points": streak.total_points,
        "streak": streak_service.streak_dict(streak, today),
        "message": None,
    }


def get_history(db: Session, user: User) -> list[dict[str, Any]]:
    rows = db.scalars(
        _uc_query()
        .where(UserChallenge.user_id == user.id)
        .order_by(UserChallenge.assigned_date.desc(), UserChallenge.id.desc())
    ).all()
    return [uc_dict(uc, user.language) for uc in rows]
