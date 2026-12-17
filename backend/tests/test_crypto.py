"""PIN hashing, JWT and Fernet encryption tests."""

from __future__ import annotations

from sqlalchemy import select

from app.db import SessionLocal
from app.models import JournalEntry, User
from app.security import (
    create_access_token,
    decode_access_token,
    decrypt_text,
    encrypt_text,
    hash_pin,
    verify_pin,
)
from tests.conftest import auth_headers, register_user


def test_pin_hash_is_bcrypt_and_verifies():
    hashed = hash_pin("123456")
    assert hashed != "123456"
    assert hashed.startswith("$2")
    assert verify_pin("123456", hashed) is True
    assert verify_pin("654321", hashed) is False
    assert verify_pin("123456", "not-a-hash") is False


def test_same_pin_gets_different_salt():
    assert hash_pin("1234") != hash_pin("1234")


def test_jwt_round_trip_and_tampering():
    token = create_access_token(42)
    assert decode_access_token(token) == 42
    assert decode_access_token(token + "x") is None
    assert decode_access_token("garbage") is None
    assert decode_access_token("") is None


def test_fernet_round_trip_and_random_nonce():
    plaintext = "आज मैंने क्लास में सवाल पूछा।"
    first = encrypt_text(plaintext)
    second = encrypt_text(plaintext)
    assert first != plaintext
    assert plaintext not in first
    assert first != second  # fresh nonce each time
    assert decrypt_text(first) == plaintext
    assert decrypt_text(second) == plaintext


def test_tampered_ciphertext_raises():
    token = encrypt_text("private note")
    tampered = token[:-4] + "AAAA"
    try:
        decrypt_text(tampered)
        raised = False
    except RuntimeError:
        raised = True
    assert raised is True


def test_journal_is_encrypted_at_rest(client):
    user = register_user(client, nickname="CryptoUser", pin="9876")
    headers = auth_headers(user["access_token"])
    secret_text = "I felt scared before the viva but I answered one question."
    response = client.post("/journal", headers=headers, json={"text": secret_text, "mood": "neutral"})
    assert response.status_code == 201
    assert response.json()["entry"]["text"] == secret_text

    with SessionLocal() as db:
        row = db.scalar(select(JournalEntry))
        assert row is not None
        assert row.text_encrypted != secret_text
        assert "viva" not in row.text_encrypted
        assert decrypt_text(row.text_encrypted) == secret_text
        db_user = db.scalar(select(User))
        assert db_user is not None
        assert db_user.pin_hash != "9876"

    listed = client.get("/journal", headers=headers).json()
    assert listed[0]["text"] == secret_text
