"""One mood check-in per user per calendar day (latest value wins)."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.user import utcnow  # noqa: F401  (kept for consistent import style)

if TYPE_CHECKING:
    from app.models.user import User


class MoodCheckin(Base):
    __tablename__ = "mood_checkins"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_mood_user_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    mood: Mapped[str] = mapped_column(String(16), nullable=False)

    user: Mapped[User] = relationship(back_populates="mood_checkins")
