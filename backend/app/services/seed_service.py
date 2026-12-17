"""Idempotent seeding of the 30 challenge rows from the JSON data file."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Challenge
from app.services.data_loader import challenges_data


def seed_challenges(db: Session) -> int:
    """Insert or update all challenges. Safe to run many times."""
    rows = {c.id: c for c in db.scalars(select(Challenge)).all()}
    for item in challenges_data():
        challenge = rows.get(item["id"])
        if challenge is None:
            challenge = Challenge(id=item["id"], day=item["day"], level=item["level"])
            db.add(challenge)
        challenge.day = item["day"]
        challenge.level = item["level"]
        challenge.category = item["category"]
        challenge.title = item["title"]
        challenge.title_hi = item["title_hi"]
        challenge.title_hinglish = item.get("title_hinglish") or item["title"]
        challenge.description = item["description"]
        challenge.description_hi = item["description_hi"]
        challenge.description_hinglish = item.get("description_hinglish") or item["description"]
        challenge.points = item["points"]
        # easier_id is set in a second pass so the referenced row always exists first.
        challenge.easier_id = None
    db.flush()
    for item in challenges_data():
        challenge = db.get(Challenge, item["id"])
        assert challenge is not None
        challenge.easier_id = item.get("easier_id")
    db.commit()
    return len(challenges_data())
