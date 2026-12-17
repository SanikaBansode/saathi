"""Progress summary and chart endpoints."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.services import progress_service

router = APIRouter(tags=["progress"])


@router.get("/progress/summary")
def get_progress_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    return progress_service.summary(db, user, today=date.today())


@router.get("/progress/charts")
def get_progress_charts(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    return progress_service.charts(db, user, today=date.today())
