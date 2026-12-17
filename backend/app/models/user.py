"""User account model. Anonymous nickname and PIN only."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

if TYPE_CHECKING:
    from app.models.assessment import Assessment
    from app.models.family import FamilyCheckin
    from app.models.gratitude import GratitudeNote
    from app.models.journal import JournalEntry
    from app.models.lift import DailyLift
    from app.models.mood_checkin import MoodCheckin
    from app.models.reframe import Reframe
    from app.models.roleplay import RoleplaySession
    from app.models.safety_event import SafetyEvent
    from app.models.streak import Streak
    from app.models.user_challenge import UserChallenge


def utcnow() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nickname: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    pin_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    goals: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    assessments: Mapped[list[Assessment]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    user_challenges: Mapped[list[UserChallenge]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    journal_entries: Mapped[list[JournalEntry]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    roleplay_sessions: Mapped[list[RoleplaySession]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    reframes: Mapped[list[Reframe]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    streak: Mapped[Streak | None] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )
    mood_checkins: Mapped[list[MoodCheckin]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    safety_events: Mapped[list[SafetyEvent]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    gratitude_notes: Mapped[list[GratitudeNote]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    family_checkins: Mapped[list[FamilyCheckin]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    daily_lifts: Mapped[list[DailyLift]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    def public_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "nickname": self.nickname,
            "language": self.language,
            "goals": list(self.goals or []),
            "created_at": self.created_at,
        }
