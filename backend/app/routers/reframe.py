"""Three-step reframe tool: negative thought, evidence, balanced thought."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import Reframe, User
from app.schemas.models import (
    ReframeCreateOut,
    ReframeIn,
    ReframeListOut,
    ReframeSuggestIn,
    ReframeSuggestOut,
)
from app.services import safety_service
from app.services.data_loader import reframe_examples_localized
from app.services.llm import get_llm

router = APIRouter(tags=["reframe"])


def _reframe_out(row: Reframe) -> dict:
    return {
        "id": row.id,
        "created_at": row.created_at,
        "negative_thought": row.negative_thought,
        "evidence": row.evidence,
        "balanced": row.balanced,
    }


@router.post("/reframes/suggest", response_model=ReframeSuggestOut)
async def suggest_balanced_thought(
    payload: ReframeSuggestIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    safety = await safety_service.evaluate(
        db,
        payload.negative_thought,
        lang=user.language,
        source="reframe",
        user_id=user.id,
        llm=get_llm(),
    )
    if safety["level"] == "CRISIS":
        return {"suggested_thought": "", "blocked": True, "safety": safety}
    suggestion = await get_llm().suggest_balanced_thought(payload.negative_thought, "", user.language)
    return {"suggested_thought": suggestion, "blocked": False, "safety": safety}


@router.post("/reframes", response_model=ReframeCreateOut, status_code=status.HTTP_201_CREATED)
async def create_reframe(
    payload: ReframeIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    combined = f"{payload.negative_thought}\n{payload.evidence}\n{payload.balanced}"
    safety = await safety_service.evaluate(
        db,
        combined,
        lang=user.language,
        source="reframe",
        user_id=user.id,
        llm=get_llm(),
    )
    if safety["level"] == "CRISIS":
        return {"reframe": None, "blocked": True, "safety": safety}

    row = Reframe(
        user_id=user.id,
        negative_thought=payload.negative_thought.strip(),
        evidence=payload.evidence.strip(),
        balanced=payload.balanced.strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"reframe": _reframe_out(row), "blocked": False, "safety": safety}


@router.get("/reframes", response_model=ReframeListOut)
def list_reframes(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(
        select(Reframe)
        .where(Reframe.user_id == user.id)
        .order_by(Reframe.created_at.desc(), Reframe.id.desc())
    ).all()
    return {
        "items": [_reframe_out(row) for row in rows],
        "examples": reframe_examples_localized(user.language),
    }
