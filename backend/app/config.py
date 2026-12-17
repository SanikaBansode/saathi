"""Application settings.

Values come from environment variables first, then `mindcare/.env`, then
`mindcare/backend/.env`. Secrets have no production defaults.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("mindcare.config")

# Local layout: <repo>/backend/app/config.py -> repo root is parents[2].
# Docker layout: /app/app/config.py -> repo root is /app (no frontend next to /).
BACKEND_DIR = Path(__file__).resolve().parents[1]
_CANDIDATE_ROOT = BACKEND_DIR.parent
REPO_ROOT = (
    _CANDIDATE_ROOT
    if (_CANDIDATE_ROOT / "frontend").is_dir() or (_CANDIDATE_ROOT / "scripts").is_dir()
    else BACKEND_DIR
)
DATA_DIR = Path(__file__).resolve().parent / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Saathi"
    app_version: str = "1.0.0"
    app_env: str = "development"
    database_url: str = f"sqlite:///{(REPO_ROOT / 'mindcare.db').as_posix()}"

    # Security. Generate real values with scripts/generate_env.py or openssl.
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7
    fernet_key: str = ""

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173,http://localhost:8080"

    # LLM adapter
    llm_provider: Literal["mock", "openai"] = "mock"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 20.0
    llm_temperature: float = 0.7

    # Optional journal mood classifier
    enable_emotion_model: bool = False
    hf_emotion_model: str = "j-hartmann/emotion-english-distilroberta-base"

    # Rate limits (requests per minute)
    rate_limit_enabled: bool = True
    rate_limit_auth_per_minute: int = 30
    rate_limit_roleplay_per_minute: int = 60

    # Streak rules
    streak_freeze_days_per_week: int = 1
    weekly_quiz_interval_days: int = 7

    @field_validator("llm_provider", mode="before")
    @classmethod
    def _normalize_llm_provider(cls, value: object) -> str:
        # Accept extra spaces or capital letters. Unknown values fall back to offline mock.
        raw = str(value or "").strip().lower()
        if raw in ("mock", "openai"):
            return raw
        logger.warning("Unknown LLM_PROVIDER=%r. Using mock client.", value)
        return "mock"

    @field_validator("llm_api_key", mode="before")
    @classmethod
    def _strip_llm_api_key(cls, value: object) -> str:
        return str(value or "").strip()

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
