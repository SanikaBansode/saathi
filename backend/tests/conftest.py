"""Test configuration. Environment variables are set before the app is imported."""

from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_TMP_DIR = Path(tempfile.mkdtemp(prefix="mindcare-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP_DIR / 'test.db').as_posix()}"
os.environ["JWT_SECRET"] = "test-jwt-secret-" + "x" * 32
os.environ["FERNET_KEY"] = Fernet.generate_key().decode()
os.environ["LLM_PROVIDER"] = "mock"
os.environ["LLM_API_KEY"] = ""
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["ENABLE_EMOTION_MODEL"] = "false"
os.environ["APP_ENV"] = "test"

from fastapi.testclient import TestClient  # noqa: E402

from app.db import (  # noqa: E402
    Base,
    SessionLocal,  # noqa: E402
    engine,
)
from app.main import app  # noqa: E402
from app.services.roleplay_store import roleplay_store  # noqa: E402
from app.services.seed_service import seed_challenges  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _prepare_database() -> Generator[None, None, None]:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_challenges(db)
    yield


@pytest.fixture(autouse=True)
def _clean_state() -> Generator[None, None, None]:
    yield
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            if table.name == "challenges":
                continue
            conn.execute(table.delete())
    roleplay_store.clear()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def register_user(
    client: TestClient,
    nickname: str = "student1",
    pin: str = "1234",
    language: str = "en",
    goals: list[str] | None = None,
) -> dict:
    response = client.post(
        "/auth/register",
        json={"nickname": nickname, "pin": pin, "language": language, "goals": goals or []},
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
