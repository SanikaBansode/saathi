"""Daily mood lift: small everyday actions, plus a gentle note on low mood days."""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import DailyLift, MoodCheckin, User
from app.schemas.models import LiftSaveIn, LiftSaveOut, LiftTodayOut
from app.services.data_loader import lift_actions, loc

router = APIRouter(tags=["lift"])

SUGGESTED_COUNT = 3
LOW_MOOD_VALUES = ("low", "stressed")
GENTLE_NOTE_DAYS = 3


def low_mood_days(db: Session, user_id: int, today: date) -> int:
    """Count low or stressed mood check-ins in a row, ending today or yesterday."""
    rows = db.scalars(
        select(MoodCheckin)
        .where(MoodCheckin.user_id == user_id)
        .order_by(MoodCheckin.date.desc())
        .limit(14)
    ).all()
    by_date = {row.date: row.mood for row in rows}
    day = today if today in by_date else today - timedelta(days=1)
    count = 0
    while by_date.get(day) in LOW_MOOD_VALUES:
        count += 1
        day -= timedelta(days=1)
    return count


def catalog(lang: str) -> list[dict]:
    return [
        {
            "id": item["id"],
            "icon": item["icon"],
            "title": loc(item["title"], lang),
            "text": loc(item["text"], lang),
        }
        for item in lift_actions()
    ]


@router.get("/lift/today", response_model=LiftTodayOut)
def get_today(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    today = date.today()
    actions = catalog(user.language)
    start = today.toordinal() % len(actions)
    suggested = [actions[(start + index) % len(actions)] for index in range(SUGGESTED_COUNT)]
    row = db.scalar(select(DailyLift).where(DailyLift.user_id == user.id, DailyLift.date == today))
    days = low_mood_days(db, user.id, today)
    return {
        "date": today,
        "suggested": suggested,
        "all_actions": actions,
        "done": list(row.actions) if row is not None else [],
        "low_mood_days": days,
        "gentle_note": days >= GENTLE_NOTE_DAYS,
    }


@router.post("/lift/today", response_model=LiftSaveOut)
def save_today(
    payload: LiftSaveIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    valid = {item["id"] for item in lift_actions()}
    unknown = [action_id for action_id in payload.action_ids if action_id not in valid]
    if unknown:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"unknown action ids: {', '.join(unknown)}",
        )
    chosen = list(dict.fromkeys(payload.action_ids))
    today = date.today()
    row = db.scalar(select(DailyLift).where(DailyLift.user_id == user.id, DailyLift.date == today))
    if row is None:
        row = DailyLift(user_id=user.id, date=today, actions=chosen)
        db.add(row)
    else:
        row.actions = chosen
    db.commit()
    return {"date": today, "done": chosen}
