"""Daily graded-exposure challenge endpoints."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.models import (
    CompleteIn,
    CompleteOut,
    StartIn,
    StartOut,
    TodayOut,
    UserChallengeOut,
)
from app.services import challenge_service

router = APIRouter(tags=["challenges"])


@router.get("/challenges/today", response_model=TodayOut)
def today_challenge(
    accept_skip: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return challenge_service.get_today(db, user, today=date.today(), accept_skip=accept_skip)


@router.get("/challenges/history", response_model=list[UserChallengeOut])
def challenge_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    return challenge_service.get_history(db, user)


@router.post("/challenges/{challenge_id}/start", response_model=StartOut)
def start_challenge(
    challenge_id: int,
    payload: StartIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return challenge_service.start_challenge(
        db,
        user,
        challenge_id=challenge_id,
        fear_before=payload.fear_before,
        use_easier=payload.use_easier,
        today=date.today(),
    )


@router.post("/challenges/{challenge_id}/complete", response_model=CompleteOut)
def complete_challenge(
    challenge_id: int,
    payload: CompleteIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return challenge_service.complete_challenge(
        db,
        user,
        challenge_id=challenge_id,
        fear_after=payload.fear_after,
        note=payload.note,
        today=date.today(),
    )
