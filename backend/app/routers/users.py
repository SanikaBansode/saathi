"""Profile, data export and account deletion for the signed-in user."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.models import PinIn, UserOut, UserUpdateIn
from app.security import verify_pin
from app.services.roleplay_store import roleplay_store
from app.services.user_service import export_user, user_out

router = APIRouter(tags=["users"])


@router.get("/me", response_model=UserOut)
def read_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    return user_out(db, user)


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if payload.language is not None:
        user.language = payload.language
    if payload.goals is not None:
        cleaned: list[str] = []
        for goal in payload.goals:
            text = goal.strip()
            if text and text not in cleaned:
                cleaned.append(text[:40])
        user.goals = cleaned[:8]
    db.commit()
    db.refresh(user)
    return user_out(db, user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(
    payload: PinIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    if not verify_pin(payload.pin, user.pin_hash):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PIN is not correct.")
    roleplay_store.delete_user(user.id)
    db.delete(user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/export")
def export_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> JSONResponse:
    data = export_user(db, user)
    return JSONResponse(
        content=data,
        headers={"Content-Disposition": 'attachment; filename="mindcare-export.json"'},
    )
