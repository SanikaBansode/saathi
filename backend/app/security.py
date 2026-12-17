"""Security helpers: PIN hashing, JWT tokens and Fernet encryption for private text."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Any

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings

_MIN_JWT_SECRET_LENGTH = 16


def hash_pin(pin: str) -> str:
    """Hash a numeric PIN with bcrypt. PINs are at most 6 digits, so the 72-byte limit is safe."""
    return bcrypt.hashpw(pin.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_pin(pin: str, pin_hash: str) -> bool:
    try:
        return bcrypt.checkpw(pin.encode("utf-8"), pin_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int | None:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        return None


@lru_cache(maxsize=4)
def _fernet_for(key: str) -> Fernet:
    return Fernet(key.encode("utf-8"))


def get_fernet() -> Fernet:
    key = get_settings().fernet_key.strip()
    if not key:
        raise RuntimeError("FERNET_KEY is not set. Run `python scripts/generate_env.py` to create .env.")
    try:
        return _fernet_for(key)
    except (ValueError, TypeError) as exc:
        raise RuntimeError(
            "FERNET_KEY is not a valid Fernet key. Run `python scripts/generate_env.py --force`."
        ) from exc


def encrypt_text(text: str) -> str:
    return get_fernet().encrypt(text.encode("utf-8")).decode("utf-8")


def decrypt_text(token: str) -> str:
    try:
        return get_fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError("Stored text could not be decrypted with the current FERNET_KEY.") from exc


def validate_security_settings() -> None:
    """Fail fast at startup if JWT or encryption secrets are missing or weak."""
    settings = get_settings()
    if not settings.jwt_secret or len(settings.jwt_secret) < _MIN_JWT_SECRET_LENGTH:
        raise RuntimeError(
            "JWT_SECRET is missing or too short (need at least 16 characters). "
            "Run `python scripts/generate_env.py` to create .env."
        )
    get_fernet()
