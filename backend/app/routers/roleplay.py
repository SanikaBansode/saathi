"""Roleplay coach endpoints. Chat messages are kept in memory and never stored."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import enforce_rate_limit, get_current_user
from app.models import RoleplaySession, User
from app.schemas.models import (
    FeedbackOut,
    RoleplayEndIn,
    RoleplayEndOut,
    RoleplayMessageIn,
    RoleplayMessageOut,
    RoleplaySaveOut,
    RoleplayScenarioOut,
    RoleplayStartIn,
    RoleplayStartOut,
)
from app.services import safety_service
from app.services.data_loader import all_scenarios, loc, scenario_by_id, scenario_title
from app.services.llm import get_llm
from app.services.roleplay_store import ActiveSession, roleplay_store

router = APIRouter(
    tags=["roleplay"],
    dependencies=[Depends(enforce_rate_limit("roleplay", "rate_limit_roleplay_per_minute", by_user=True))],
)

_SAFE_REPLY = {
    "en": "Let us pause for a moment. Take a slow breath. What would you like to say next?",
    "hi": "चलिए एक पल रुकते हैं। एक धीमी साँस लें। आप आगे क्या कहना चाहेंगे?",
    "hinglish": "Chaliye ek pal rukte hain. Ek slow breath lo. Aap aage kya kehna chahoge?",
}


def _scenario_out(scenario: dict[str, Any], lang: str) -> dict[str, Any]:
    return {
        "id": scenario["id"],
        "title": scenario_title(scenario, lang),
        "category": scenario["category"],
        "character": scenario["character"],
        "character_description": loc(scenario["character_description"], lang),
        "goal": loc(scenario["goal"], lang),
        "sample_sentence": loc(scenario["sample_sentence"], lang),
        "difficulties": {
            name: {"behaviour": loc(data["behaviour"], lang)}
            for name, data in scenario["difficulties"].items()
        },
    }


def _opening_line(scenario: dict[str, Any], difficulty: str, lang: str) -> str:
    replies = scenario["difficulties"][difficulty]["replies"]
    language_replies = replies.get(lang) or replies["en"]
    return language_replies[0]


@router.get("/roleplay/scenarios", response_model=list[RoleplayScenarioOut])
def list_scenarios(user: User = Depends(get_current_user)) -> list[dict[str, Any]]:
    return [_scenario_out(scenario, user.language) for scenario in all_scenarios()]


@router.post("/roleplay/start", response_model=RoleplayStartOut, status_code=status.HTTP_201_CREATED)
def start_roleplay(
    payload: RoleplayStartIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    scenario = scenario_by_id(payload.scenario_id)
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scenario not found.")
    opening = _opening_line(scenario, payload.difficulty, user.language)
    db_session = RoleplaySession(user_id=user.id, scenario_id=scenario["id"], difficulty=payload.difficulty)
    db.add(db_session)
    db.commit()
    db.refresh(db_session)

    roleplay_store.put(
        ActiveSession(
            session_id=db_session.id,
            user_id=user.id,
            scenario_id=scenario["id"],
            difficulty=payload.difficulty,
            messages=[{"role": "assistant", "content": opening}],
            bot_turns=1,
        )
    )
    return {
        "session_id": db_session.id,
        "scenario": _scenario_out(scenario, user.language),
        "difficulty": payload.difficulty,
        "opening_message": opening,
        "max_turns": int(scenario.get("max_turns", 10)),
    }


@router.post("/roleplay/message", response_model=RoleplayMessageOut)
async def send_message(
    payload: RoleplayMessageIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    session = roleplay_store.get(payload.session_id, user.id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Practice session not found or expired. Please start a new practice.",
        )
    scenario = scenario_by_id(session.scenario_id)
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scenario not found.")
    max_turns = int(scenario.get("max_turns", 10))
    if session.ended or session.bot_turns >= max_turns:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This practice session has ended. Ask for feedback or start a new practice.",
        )

    llm = get_llm()
    safety = await safety_service.evaluate(
        db,
        payload.message,
        lang=user.language,
        source="roleplay",
        user_id=user.id,
        llm=llm,
    )
    if safety["level"] == "CRISIS":
        # Block the message: do not send it to the character and do not store it.
        return {
            "blocked": True,
            "reply": None,
            "ended": False,
            "safety": safety,
            "messages": session.messages,
        }

    session.messages.append({"role": "user", "content": payload.message})
    reply = await llm.roleplay_reply(
        scenario, session.difficulty, session.messages, payload.message, user.language
    )
    # Output guard: never pass a reply that contains crisis or distress keywords.
    if safety_service.check(reply, user.language)["level"] != "SAFE":
        reply = _SAFE_REPLY.get(user.language, _SAFE_REPLY["en"])
    session.messages.append({"role": "assistant", "content": reply})
    session.bot_turns += 1
    session.ended = session.bot_turns >= max_turns

    return {
        "blocked": False,
        "reply": reply,
        "ended": session.ended,
        "safety": safety,
        "messages": session.messages,
    }


@router.post("/roleplay/end", response_model=RoleplayEndOut)
async def end_roleplay(
    payload: RoleplayEndIn,
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    session = roleplay_store.get(payload.session_id, user.id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Practice session not found or expired. Please start a new practice.",
        )
    scenario = scenario_by_id(session.scenario_id)
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scenario not found.")

    if session.feedback is None:
        raw_feedback = await get_llm().roleplay_feedback(
            scenario, session.difficulty, session.messages, user.language
        )
        session.feedback = FeedbackOut(**raw_feedback).model_dump()
    session.ended = True
    return {"session_id": session.session_id, "feedback": session.feedback, "saved": False}


@router.post("/roleplay/{session_id}/save", response_model=RoleplaySaveOut)
def save_roleplay_feedback(
    session_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    db_session = db.get(RoleplaySession, session_id)
    if db_session is None or db_session.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Practice session not found.")

    active = roleplay_store.get(session_id, user.id)
    feedback = active.feedback if active is not None else None
    if feedback is None:
        if db_session.saved and db_session.feedback_json:
            feedback = db_session.feedback_json
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Finish the practice and get feedback before saving.",
            )

    validated = FeedbackOut(**feedback).model_dump()
    db_session.feedback_json = validated
    db_session.saved = True
    db.commit()
    db.refresh(db_session)
    return {
        "id": db_session.id,
        "scenario_id": db_session.scenario_id,
        "difficulty": db_session.difficulty,
        "started_at": db_session.started_at,
        "feedback": validated,
    }
