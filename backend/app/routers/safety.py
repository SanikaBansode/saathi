"""Standalone safety check endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.models import SafetyCheckIn, SafetyOut
from app.services import safety_service
from app.services.llm import get_llm

router = APIRouter(tags=["safety"])


@router.post("/safety/check", response_model=SafetyOut)
async def safety_check(
    payload: SafetyCheckIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return await safety_service.evaluate(
        db,
        payload.text,
        lang=user.language,
        source=payload.source,
        user_id=user.id,
        llm=get_llm(),
    )
