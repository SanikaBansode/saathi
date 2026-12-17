"""Calm tools: affirmations and encrypted gratitude notes."""

from __future__ import annotations

import json
import random
from datetime import date

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import GratitudeNote, User
from app.schemas.models import (
    AffirmationOut,
    GratitudeCreateOut,
    GratitudeIn,
    Language,
)
from app.security import decrypt_text, encrypt_text
from app.services import safety_service
from app.services.data_loader import affirmations, loc
from app.services.llm import get_llm

router = APIRouter(tags=["calm"])


@router.get("/calm/affirmation", response_model=AffirmationOut)
def get_affirmation(
    lang: Language | None = None,
    user: User = Depends(get_current_user),
) -> dict:
    chosen = lang or user.language
    item = random.choice(affirmations())
    return {"affirmation": loc(item, chosen), "lang": chosen}


def _note_out(note: GratitudeNote | None) -> dict | None:
    if note is None:
        return None
    return {"date": note.date, "items": json.loads(decrypt_text(note.items_encrypted))}


@router.get("/calm/gratitude")
def get_today_gratitude(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    note = db.scalar(
        select(GratitudeNote)
        .where(GratitudeNote.user_id == user.id, GratitudeNote.date == date.today())
        .order_by(GratitudeNote.id.desc())
        .limit(1)
    )
    return {"note": _note_out(note)}


@router.post("/calm/gratitude", response_model=GratitudeCreateOut, status_code=status.HTTP_201_CREATED)
async def save_gratitude(
    payload: GratitudeIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    combined = "\n".join(payload.items)
    safety = await safety_service.evaluate(
        db,
        combined,
        lang=user.language,
        source="gratitude",
        user_id=user.id,
        llm=get_llm(),
    )
    if safety["level"] == "CRISIS":
        return {"note": None, "blocked": True, "safety": safety}

    today = date.today()
    note = db.scalar(
        select(GratitudeNote)
        .where(GratitudeNote.user_id == user.id, GratitudeNote.date == today)
        .order_by(GratitudeNote.id.desc())
        .limit(1)
    )
    encrypted = encrypt_text(json.dumps(payload.items, ensure_ascii=False))
    if note is None:
        note = GratitudeNote(user_id=user.id, date=today, items_encrypted=encrypted)
        db.add(note)
    else:
        note.items_encrypted = encrypted
    db.commit()
    db.refresh(note)
    return {"note": _note_out(note), "blocked": False, "safety": safety}
