"""Family and home stress: a short check-in and talk scripts."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import FamilyCheckin, User
from app.schemas.models import (
    FamilyCheckinIn,
    FamilyOverviewOut,
    FamilyResultOut,
)
from app.services.data_loader import family_checkin_data, family_scripts, loc

router = APIRouter(tags=["family"])

HISTORY_LIMIT = 7


def band_for(score: int) -> tuple[str, dict]:
    """Map a 4 to 20 score to a band. This is a self-help check, not a test."""
    bands = family_checkin_data()["bands"]
    for key in ("low", "medium", "high"):
        if score <= bands[key]["max"]:
            return key, bands[key]
    return "high", bands["high"]


def checkin_out(row: FamilyCheckin, lang: str) -> dict:
    key, band = band_for(row.score)
    return {
        "date": row.date,
        "score": row.score,
        "band": key,
        "band_title": loc(band["title"], lang),
        "top_area": row.top_area,
    }


@router.get("/family/overview", response_model=FamilyOverviewOut)
def get_overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    lang = user.language
    data = family_checkin_data()
    statements = [{"id": item["id"], "text": loc(item["text"], lang)} for item in data["statements"]]
    scripts = [
        {
            "id": item["id"],
            "title": loc(item["title"], lang),
            "situation": loc(item["situation"], lang),
            "opening": loc(item["opening"], lang),
            "say": loc(item["say"], lang),
            "ask": loc(item["ask"], lang),
            "avoid": loc(item["avoid"], lang),
        }
        for item in family_scripts()
    ]
    rows = db.scalars(
        select(FamilyCheckin)
        .where(FamilyCheckin.user_id == user.id)
        .order_by(FamilyCheckin.date.desc())
        .limit(HISTORY_LIMIT)
    ).all()
    today = date.today()
    today_row = next((row for row in rows if row.date == today), None)
    return {
        "statements": statements,
        "scripts": scripts,
        "today": checkin_out(today_row, lang) if today_row is not None else None,
        "history": [checkin_out(row, lang) for row in rows],
    }


@router.post("/family/checkin", response_model=FamilyResultOut, status_code=status.HTTP_201_CREATED)
def save_checkin(
    payload: FamilyCheckinIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    data = family_checkin_data()
    ids = [item["id"] for item in data["statements"]]
    if set(payload.answers) != set(ids):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"answers must have exactly these keys: {', '.join(ids)}",
        )

    score = sum(payload.answers.values())
    top_area = max(ids, key=lambda key: payload.answers[key])
    today = date.today()
    row = db.scalar(
        select(FamilyCheckin).where(FamilyCheckin.user_id == user.id, FamilyCheckin.date == today)
    )
    if row is None:
        row = FamilyCheckin(user_id=user.id, date=today, score=score, top_area=top_area)
        db.add(row)
    else:
        row.score = score
        row.top_area = top_area
    db.commit()
    db.refresh(row)

    _key, band = band_for(score)
    return {
        "checkin": checkin_out(row, user.language),
        "tips": [loc(tip, user.language) for tip in band["tips"]],
    }
