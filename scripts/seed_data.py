"""Seed MindCare with the 30 challenges and a ready demo account.

Run from the repo root:
    backend/.venv/Scripts/python.exe scripts/seed_data.py
    (Linux/macOS) backend/.venv/bin/python scripts/seed_data.py

Demo login: nickname `demo`, PIN `123456`.
Safe to run again: the demo user is removed and rebuilt; challenges are upserted.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
# Local repo: app lives in backend/app. Docker image: app lives in /app/app (REPO_ROOT).
APP_PARENT = BACKEND_DIR if (BACKEND_DIR / "app").is_dir() else REPO_ROOT
if str(APP_PARENT) not in sys.path:
    sys.path.insert(0, str(APP_PARENT))

from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import (  # noqa: E402
    Assessment,
    Challenge,
    GratitudeNote,
    JournalEntry,
    MoodCheckin,
    Reframe,
    RoleplaySession,
    User,
    UserChallenge,
)
from app.security import encrypt_text, hash_pin  # noqa: E402
from app.services import streak_service  # noqa: E402
from app.services.seed_service import seed_challenges  # noqa: E402

DEMO_NICKNAME = "demo"
DEMO_PIN = "123456"

# Completed challenges: (challenge_id, days_ago, fear_before, fear_after, note)
DEMO_CHALLENGES = [
    (1, 13, 6, 4, "Wrote three lines before bed. Felt lighter."),
    (2, 12, 7, 5, "Four rounds of box breathing in the morning."),
    (3, 11, 5, 3, "Smiled at the security uncle and said good morning."),
    (4, 10, 7, 4, "Asked a classmate for a pen. She smiled."),
    (5, 3, 6, 3, "Messaged a classmate a question about the lab."),
    (6, 2, 7, 4, "Asked a question in the tutorial class."),
    (7, 1, 6, 3, "Shared one point in the group discussion."),
]


def _at(day: date, hour: int = 18) -> datetime:
    return datetime(day.year, day.month, day.day, hour, 0, tzinfo=UTC)


def seed_demo(db) -> User:
    existing = db.scalar(select(User).where(User.nickname == DEMO_NICKNAME))
    if existing is not None:
        db.delete(existing)
        db.commit()

    today = date.today()
    user = User(
        nickname=DEMO_NICKNAME,
        pin_hash=hash_pin(DEMO_PIN),
        language="en",
        goals=["speaking", "social", "saying_no"],
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Two quiz results: a baseline 3 weeks ago and a retake last week.
    db.add(
        Assessment(
            user_id=user.id,
            date=today - timedelta(days=21),
            speaking=2,
            family=2,
            social=1,
            saying_no=2,
            exam_pressure=2,
            total=9,
        )
    )
    db.add(
        Assessment(
            user_id=user.id,
            date=today - timedelta(days=7),
            speaking=3,
            family=3,
            social=2,
            saying_no=2,
            exam_pressure=2,
            total=12,
        )
    )

    total_points = 0
    for challenge_id, days_ago, fear_before, fear_after, note in DEMO_CHALLENGES:
        day = today - timedelta(days=days_ago)
        challenge = db.get(Challenge, challenge_id)
        if challenge is None:
            raise RuntimeError(f"Challenge {challenge_id} is missing. Run seed_challenges first.")
        bonus = 5 if fear_after < fear_before else 0
        db.add(
            UserChallenge(
                user_id=user.id,
                challenge_id=challenge_id,
                assigned_date=day,
                status="completed",
                fear_before=fear_before,
                fear_after=fear_after,
                note=note,
                completed_at=_at(day),
            )
        )
        db.commit()
        streak_service.record_activity(db, user.id, day, points=challenge.points + bonus)
        total_points += challenge.points + bonus

    moods = [
        (6, "low"),
        (5, "neutral"),
        (4, "calm"),
        (3, "stressed"),
        (2, "neutral"),
        (1, "happy"),
        (0, "calm"),
    ]
    for days_ago, mood in moods:
        db.add(MoodCheckin(user_id=user.id, date=today - timedelta(days=days_ago), mood=mood))

    journal_entries = [
        (5, "low", "Feeling low today. Ate lunch alone and scrolled my phone. Tomorrow I will sit near Riya."),
        (2, "neutral", "Asked a question in class. My voice shook but the teacher nodded. Nobody laughed."),
        (0, "calm", "Wrote three lines like the challenge said. I feel a little lighter."),
    ]
    for days_ago, mood, text in journal_entries:
        db.add(
            JournalEntry(
                user_id=user.id,
                created_at=_at(today - timedelta(days=days_ago), 20),
                mood=mood,
                text_encrypted=encrypt_text(text),
            )
        )

    db.add(
        Reframe(
            user_id=user.id,
            created_at=_at(today - timedelta(days=2), 21),
            negative_thought="Everyone will laugh at me if I speak in class.",
            evidence="For: I was quiet in the first week. Against: the teacher nodded when I asked a question; nobody laughed.",
            balanced="Some people may look up, but most are busy with their own notes. I can ask one question.",
        )
    )

    feedback = {
        "summary": (
            "You practised 'Introduce yourself to a new classmate' with Arjun for 4 turns. "
            "You spoke up, and that is real practice. Read the tips below and try the scene again when you feel ready."
        ),
        "strengths": [
            "You stayed in the conversation for 4 turns and kept going even when it felt hard.",
            "You gave details instead of one-word answers, so the other person could respond.",
            "You asked a question, which kept the other person involved.",
        ],
        "improvements": [
            "Next time, try one short sentence first and then pause, so Arjun can reply.",
            "Keep your tone steady. A calm voice shows confidence even when you feel nervous.",
        ],
        "try_saying": [
            "Hi, I am Meera. I sit in the second row. Is this seat taken?",
            "Can you tell me more about that?",
        ],
    }
    db.add(
        RoleplaySession(
            user_id=user.id,
            scenario_id="introduce_yourself",
            difficulty="easy",
            started_at=_at(today - timedelta(days=3), 19),
            feedback_json=feedback,
            saved=True,
        )
    )

    db.add(
        GratitudeNote(
            user_id=user.id,
            date=today - timedelta(days=1),
            items_encrypted=encrypt_text(
                json.dumps(
                    [
                        "My lab partner Helped me with the assignment.",
                        "Chai and samosa in the canteen.",
                        "I spoke up once in class and survived.",
                    ],
                    ensure_ascii=False,
                )
            ),
        )
    )

    db.commit()
    print(f"Demo user ready: nickname={DEMO_NICKNAME} pin={DEMO_PIN} total_points={total_points}")
    return user


def main() -> int:
    init_db()
    with SessionLocal() as db:
        count = seed_challenges(db)
        print(f"Challenges seeded: {count}")
        seed_demo(db)
    print("Seed complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
