"""Encrypted private journal and mood check-in endpoints."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import JournalEntry, MoodCheckin, User
from app.schemas.models import (
    JournalCreateOut,
    JournalEntryOut,
    JournalIn,
    MoodIn,
    MoodOut,
)
from app.security import decrypt_text, encrypt_text
from app.services import safety_service
from app.services.emotion_service import emotion_hint
from app.services.llm import get_llm

router = APIRouter(tags=["journal"])


@router.post("/journal", response_model=JournalCreateOut, status_code=status.HTTP_201_CREATED)
async def create_journal_entry(
    payload: JournalIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    safety = await safety_service.evaluate(
        db,
        payload.text,
        lang=user.language,
        source="journal",
        user_id=user.id,
        llm=get_llm(),
    )
    if safety["level"] == "CRISIS":
        return {"entry": None, "blocked": True, "safety": safety, "emotion_hint": None}

    entry = JournalEntry(
        user_id=user.id,
        mood=payload.mood,
        text_encrypted=encrypt_text(payload.text),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {
        "entry": {
            "id": entry.id,
            "created_at": entry.created_at,
            "mood": entry.mood,
            "text": payload.text,
        },
        "blocked": False,
        "safety": safety,
        "emotion_hint": emotion_hint(payload.text),
    }


@router.get("/journal", response_model=list[JournalEntryOut])
def list_journal_entries(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(JournalEntry)
        .where(JournalEntry.user_id == user.id)
        .order_by(JournalEntry.created_at.desc(), JournalEntry.id.desc())
    ).all()
    return [
        {
            "id": entry.id,
            "created_at": entry.created_at,
            "mood": entry.mood,
            "text": decrypt_text(entry.text_encrypted),
        }
        for entry in rows
    ]


@router.delete("/journal/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal_entry(
    entry_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    entry = db.scalar(
        select(JournalEntry).where(JournalEntry.id == entry_id, JournalEntry.user_id == user.id)
    )
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found.")
    db.delete(entry)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/mood", response_model=MoodOut)
def set_mood(
    payload: MoodIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    today = date.today()
    row = db.scalar(
        select(MoodCheckin).where(MoodCheckin.user_id == user.id, MoodCheckin.date == today)
    )
    if row is None:
        row = MoodCheckin(user_id=user.id, date=today, mood=payload.mood)
        db.add(row)
    else:
        row.mood = payload.mood
    db.commit()
    return {"date": today, "mood": payload.mood}
