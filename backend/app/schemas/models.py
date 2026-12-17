"""Pydantic request and response models."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

Language = Literal["en", "hi", "hinglish"]
Mood = Literal["happy", "calm", "neutral", "low", "stressed"]
Difficulty = Literal["easy", "medium", "hard"]
SafetyLevel = Literal["SAFE", "DISTRESS", "CRISIS"]
SafetySource = Literal["check", "journal", "roleplay", "reframe", "gratitude"]

QUIZ_KEYS = ("speaking", "family", "social", "saying_no", "exam_pressure")


# ---------- Auth and profile ----------
class RegisterIn(BaseModel):
    nickname: str = Field(min_length=3, max_length=20, pattern=r"^[A-Za-z0-9_]+$")
    pin: str = Field(min_length=4, max_length=6, pattern=r"^\d{4,6}$")
    language: Language = "en"
    goals: list[str] = Field(default_factory=list, max_length=8)


class LoginIn(BaseModel):
    nickname: str = Field(min_length=1, max_length=40)
    pin: str = Field(min_length=1, max_length=12)


class UserOut(BaseModel):
    id: int
    nickname: str
    language: Language
    goals: list[str]
    created_at: datetime
    onboarding_complete: bool = False


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserUpdateIn(BaseModel):
    language: Language | None = None
    goals: list[str] | None = Field(default=None, max_length=8)


class PinIn(BaseModel):
    pin: str = Field(min_length=1, max_length=12)


# ---------- Quiz / assessments ----------
class QuizQuestionOut(BaseModel):
    id: str
    category: str
    text: str


class AssessmentIn(BaseModel):
    answers: dict[str, int]

    @field_validator("answers")
    @classmethod
    def _validate_answers(cls, value: dict[str, int]) -> dict[str, int]:
        if set(value.keys()) != set(QUIZ_KEYS):
            raise ValueError(f"answers must have exactly these keys: {', '.join(QUIZ_KEYS)}")
        for key, score in value.items():
            if not isinstance(score, int) or isinstance(score, bool) or not 1 <= score <= 5:
                raise ValueError(f"{key} must be an integer from 1 to 5")
        return value


class AssessmentOut(BaseModel):
    id: int
    date: date
    speaking: int
    family: int
    social: int
    saying_no: int
    exam_pressure: int
    total: int


# ---------- Challenges ----------
class ChallengeOut(BaseModel):
    id: int
    day: int
    level: int
    category: str
    title: str
    description: str
    points: int
    easier_id: int | None = None


class UserChallengeOut(BaseModel):
    id: int
    challenge_id: int
    challenge: ChallengeOut
    assigned_date: date
    status: str
    fear_before: int | None = None
    fear_after: int | None = None
    note: str | None = None
    completed_at: datetime | None = None


class TodayOut(BaseModel):
    challenge: UserChallengeOut | None = None
    easier_suggestion: ChallengeOut | None = None
    skip_offer: bool = False
    skip_suggestion: ChallengeOut | None = None
    message: str | None = None


class StartIn(BaseModel):
    fear_before: int = Field(ge=1, le=10)
    use_easier: bool = False


class StartOut(BaseModel):
    challenge: UserChallengeOut
    easier_suggestion: ChallengeOut | None = None
    message: str | None = None


class CompleteIn(BaseModel):
    fear_after: int = Field(ge=1, le=10)
    note: str | None = Field(default=None, max_length=500)


class StreakOut(BaseModel):
    current: int
    longest: int
    total_points: int
    last_active_date: date | None = None
    freeze_available: bool = True


class CompleteOut(BaseModel):
    challenge: UserChallengeOut
    points_awarded: int
    total_points: int
    streak: StreakOut
    message: str | None = None


# ---------- Safety ----------
class SafetyOut(BaseModel):
    level: SafetyLevel
    matched: bool
    payload: dict[str, Any] | None = None


class SafetyCheckIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    source: SafetySource = "check"


# ---------- Journal and mood ----------
class JournalIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    mood: Mood


class JournalEntryOut(BaseModel):
    id: int
    created_at: datetime
    mood: Mood
    text: str


class JournalCreateOut(BaseModel):
    entry: JournalEntryOut | None = None
    blocked: bool = False
    safety: SafetyOut
    emotion_hint: str | None = None


class MoodIn(BaseModel):
    mood: Mood


class MoodOut(BaseModel):
    date: date
    mood: Mood


# ---------- Roleplay ----------
class RoleplayScenarioOut(BaseModel):
    id: str
    title: str
    category: str
    character: str
    character_description: str
    goal: str
    sample_sentence: str
    difficulties: dict[str, dict[str, str]]


class RoleplayStartIn(BaseModel):
    scenario_id: str = Field(min_length=1, max_length=64)
    difficulty: Difficulty = "easy"


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class RoleplayStartOut(BaseModel):
    session_id: int
    scenario: RoleplayScenarioOut
    difficulty: Difficulty
    opening_message: str
    max_turns: int


class RoleplayMessageIn(BaseModel):
    session_id: int
    message: str = Field(min_length=1, max_length=2000)


class RoleplayMessageOut(BaseModel):
    blocked: bool = False
    reply: str | None = None
    ended: bool = False
    safety: SafetyOut
    messages: list[ChatMessage]


class RoleplayEndIn(BaseModel):
    session_id: int


class FeedbackOut(BaseModel):
    summary: str
    strengths: list[str]
    improvements: list[str]
    try_saying: list[str]


class RoleplayEndOut(BaseModel):
    session_id: int
    feedback: FeedbackOut
    saved: bool = False


class RoleplaySaveOut(BaseModel):
    id: int
    scenario_id: str
    difficulty: Difficulty
    started_at: datetime
    feedback: FeedbackOut


# ---------- Reframe ----------
class ReframeSuggestIn(BaseModel):
    negative_thought: str = Field(min_length=1, max_length=1000)


class ReframeSuggestOut(BaseModel):
    suggested_thought: str
    blocked: bool = False
    safety: SafetyOut


class ReframeIn(BaseModel):
    negative_thought: str = Field(min_length=1, max_length=1000)
    evidence: str = Field(min_length=1, max_length=1000)
    balanced: str = Field(min_length=1, max_length=1000)


class ReframeOut(BaseModel):
    id: int
    created_at: datetime
    negative_thought: str
    evidence: str
    balanced: str


class ReframeCreateOut(BaseModel):
    reframe: ReframeOut | None = None
    blocked: bool = False
    safety: SafetyOut


class ReframeExampleOut(BaseModel):
    id: int
    negative_thought: str
    evidence: str
    balanced: str


class ReframeListOut(BaseModel):
    items: list[ReframeOut]
    examples: list[ReframeExampleOut]


# ---------- Calm ----------
class AffirmationOut(BaseModel):
    affirmation: str
    lang: str


class GratitudeIn(BaseModel):
    items: list[str] = Field(min_length=1, max_length=3)

    @field_validator("items")
    @classmethod
    def _validate_items(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            text = item.strip()
            if not text:
                raise ValueError("Gratitude items must not be empty")
            if len(text) > 200:
                raise ValueError("Each gratitude item must be 200 characters or fewer")
            cleaned.append(text)
        return cleaned


class GratitudeOut(BaseModel):
    date: date
    items: list[str]


class GratitudeCreateOut(BaseModel):
    note: GratitudeOut | None = None
    blocked: bool = False
    safety: SafetyOut


# ---------- Family and home stress ----------
class FamilyStatementOut(BaseModel):
    id: str
    text: str


class FamilyScriptOut(BaseModel):
    id: str
    title: str
    situation: str
    opening: str
    say: str
    ask: str
    avoid: str


class FamilyCheckinOut(BaseModel):
    date: date
    score: int
    band: Literal["low", "medium", "high"]
    band_title: str
    top_area: str


class FamilyCheckinIn(BaseModel):
    answers: dict[str, int] = Field(min_length=1, max_length=8)

    @field_validator("answers")
    @classmethod
    def _validate_answers(cls, value: dict[str, int]) -> dict[str, int]:
        for key, score in value.items():
            if not isinstance(score, int) or isinstance(score, bool) or not 1 <= score <= 5:
                raise ValueError(f"{key} must be an integer from 1 to 5")
        return value


class FamilyOverviewOut(BaseModel):
    statements: list[FamilyStatementOut]
    scripts: list[FamilyScriptOut]
    today: FamilyCheckinOut | None = None
    history: list[FamilyCheckinOut] = Field(default_factory=list)


class FamilyResultOut(BaseModel):
    checkin: FamilyCheckinOut
    tips: list[str]


# ---------- Daily mood lift ----------
class LiftActionOut(BaseModel):
    id: str
    icon: str
    title: str
    text: str


class LiftTodayOut(BaseModel):
    date: date
    suggested: list[LiftActionOut]
    all_actions: list[LiftActionOut]
    done: list[str]
    low_mood_days: int
    gentle_note: bool


class LiftSaveIn(BaseModel):
    action_ids: list[str] = Field(default_factory=list, max_length=12)


class LiftSaveOut(BaseModel):
    date: date
    done: list[str]
