"""Streak, points and one freeze day per ISO week."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.models import Streak


def iso_week_key(day: date) -> str:
    iso = day.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def get_or_create_streak(db: Session, user_id: int) -> Streak:
    streak = db.get(Streak, user_id)
    if streak is None:
        streak = Streak(user_id=user_id, current_streak=0, longest_streak=0, total_points=0)
        db.add(streak)
        db.flush()
    return streak


def effective_streak(streak: Streak | None, today: date) -> int:
    """Streak as shown to the user today. A gap of 2 days is covered if the weekly freeze is unused."""
    if streak is None or streak.last_active_date is None:
        return 0
    gap = (today - streak.last_active_date).days
    if gap < 0:
        return streak.current_streak
    if gap <= 1:
        return streak.current_streak
    if gap == 2 and streak.freeze_used_week != iso_week_key(today):
        return streak.current_streak
    return 0


def freeze_available(streak: Streak | None, today: date) -> bool:
    if streak is None or streak.last_active_date is None:
        return False
    return streak.freeze_used_week != iso_week_key(today)


def record_activity(db: Session, user_id: int, day: date, points: int = 0) -> Streak:
    """Record activity on `day` and add points.

    Rules:
    - same day: streak does not change
    - next day (gap 1): streak + 1
    - gap 2 with the weekly freeze not yet used this week: streak + 1 and the freeze is used
    - any other gap: streak resets to 1
    - longest streak is the maximum ever reached
    """
    streak = get_or_create_streak(db, user_id)
    last = streak.last_active_date
    week = iso_week_key(day)

    if last is None:
        streak.current_streak = 1
    elif day > last:
        gap = (day - last).days
        if gap == 1:
            streak.current_streak += 1
        elif gap == 2:
            if streak.freeze_used_week != week:
                streak.current_streak += 1
                streak.freeze_used_week = week
            else:
                streak.current_streak = 1
        else:
            streak.current_streak = 1

    if last is None or day > last:
        streak.last_active_date = day
    streak.longest_streak = max(streak.longest_streak, streak.current_streak)
    streak.total_points += max(points, 0)
    db.commit()
    db.refresh(streak)
    return streak


def streak_dict(streak: Streak | None, today: date) -> dict[str, Any]:
    return {
        "current": effective_streak(streak, today),
        "longest": streak.longest_streak if streak else 0,
        "total_points": streak.total_points if streak else 0,
        "last_active_date": streak.last_active_date.isoformat() if streak and streak.last_active_date else None,
        "freeze_available": freeze_available(streak, today),
    }
