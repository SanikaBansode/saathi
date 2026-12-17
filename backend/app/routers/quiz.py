"""Confidence quiz questions and assessments."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import Assessment, User
from app.schemas.models import QUIZ_KEYS, AssessmentIn, AssessmentOut, Language, QuizQuestionOut
from app.services.data_loader import quiz_question_text, quiz_questions

router = APIRouter(tags=["quiz"])


@router.get("/quiz/questions", response_model=list[QuizQuestionOut])
def get_questions(
    lang: Language | None = Query(default=None, description="Question language. Defaults to the user's language."),
    user: User = Depends(get_current_user),
) -> list[dict]:
    chosen = lang or user.language
    return [
        {"id": q["id"], "category": q["category"], "text": quiz_question_text(q, chosen)}
        for q in quiz_questions()
    ]


def _assessment_out(a: Assessment) -> dict:
    return {
        "id": a.id,
        "date": a.date,
        "speaking": a.speaking,
        "family": a.family,
        "social": a.social,
        "saying_no": a.saying_no,
        "exam_pressure": a.exam_pressure,
        "total": a.total,
    }


@router.post("/assessments", response_model=AssessmentOut, status_code=status.HTTP_201_CREATED)
def create_assessment(
    payload: AssessmentIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    answers = payload.answers
    assessment = Assessment(
        user_id=user.id,
        date=date.today(),
        speaking=answers["speaking"],
        family=answers["family"],
        social=answers["social"],
        saying_no=answers["saying_no"],
        exam_pressure=answers["exam_pressure"],
        total=sum(answers[key] for key in QUIZ_KEYS),
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return _assessment_out(assessment)


@router.get("/assessments", response_model=list[AssessmentOut])
def list_assessments(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(Assessment).where(Assessment.user_id == user.id).order_by(Assessment.date, Assessment.id)
    ).all()
    return [_assessment_out(a) for a in rows]
