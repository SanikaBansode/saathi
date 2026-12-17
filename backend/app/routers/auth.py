"""Registration and login with nickname + PIN."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import enforce_rate_limit
from app.models import User
from app.schemas.models import AuthOut, LoginIn, RegisterIn
from app.security import create_access_token, hash_pin, verify_pin
from app.services.user_service import user_out

router = APIRouter(tags=["auth"])

_auth_limit = enforce_rate_limit("auth", "rate_limit_auth_per_minute", by_user=False)


def _clean_goals(goals: list[str]) -> list[str]:
    cleaned: list[str] = []
    for goal in goals:
        text = goal.strip()
        if text and text not in cleaned:
            cleaned.append(text[:40])
    return cleaned[:8]


@router.post(
    "/auth/register",
    response_model=AuthOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_auth_limit)],
)
def register(payload: RegisterIn, db: Session = Depends(get_db)) -> dict:
    nickname = payload.nickname.strip()
    existing = db.scalar(select(User).where(func.lower(User.nickname) == nickname.lower()))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This nickname is already taken. Please choose another one.",
        )
    user = User(
        nickname=nickname,
        pin_hash=hash_pin(payload.pin),
        language=payload.language,
        goals=_clean_goals(payload.goals),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "user": user_out(db, user)}


@router.post("/auth/login", response_model=AuthOut, dependencies=[Depends(_auth_limit)])
def login(payload: LoginIn, db: Session = Depends(get_db)) -> dict:
    nickname = payload.nickname.strip()
    user = db.scalar(select(User).where(func.lower(User.nickname) == nickname.lower()))
    if user is None or not verify_pin(payload.pin, user.pin_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nickname or PIN is not correct.",
        )
    return {"access_token": create_access_token(user.id), "token_type": "bearer", "user": user_out(db, user)}
