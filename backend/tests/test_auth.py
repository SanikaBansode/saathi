"""Auth, profile, quiz and account tests."""

from __future__ import annotations

from tests.conftest import auth_headers, register_user

QUIZ_ANSWERS = {"speaking": 2, "family": 3, "social": 1, "saying_no": 4, "exam_pressure": 2}


def test_register_returns_token_and_user(client):
    data = register_user(client, nickname="Asha_1", pin="4821", language="hi", goals=["speaking", "social"])
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["user"]["nickname"] == "Asha_1"
    assert data["user"]["language"] == "hi"
    assert data["user"]["goals"] == ["speaking", "social"]
    assert data["user"]["onboarding_complete"] is False
    assert "pin" not in str(data).lower().replace("pin_hash", "")


def test_register_rejects_duplicate_nickname_case_insensitive(client):
    register_user(client, nickname="Student_One")
    response = client.post("/auth/register", json={"nickname": "student_one", "pin": "1234"})
    assert response.status_code == 409


def test_register_validates_nickname_and_pin(client):
    assert client.post("/auth/register", json={"nickname": "ab", "pin": "1234"}).status_code == 422
    assert client.post("/auth/register", json={"nickname": "valid_name", "pin": "12"}).status_code == 422
    assert client.post("/auth/register", json={"nickname": "valid_name", "pin": "abcd"}).status_code == 422
    assert client.post("/auth/register", json={"nickname": "bad name!", "pin": "1234"}).status_code == 422
    assert (
        client.post(
            "/auth/register", json={"nickname": "valid_name", "pin": "1234", "language": "fr"}
        ).status_code
        == 422
    )


def test_login_ok_and_failures(client):
    register_user(client, nickname="Ravi", pin="2468")
    ok = client.post("/auth/login", json={"nickname": "ravi", "pin": "2468"})
    assert ok.status_code == 200
    assert ok.json()["user"]["nickname"] == "Ravi"
    assert client.post("/auth/login", json={"nickname": "Ravi", "pin": "0000"}).status_code == 401
    assert client.post("/auth/login", json={"nickname": "nobody", "pin": "2468"}).status_code == 401


def test_me_requires_valid_token(client):
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers=auth_headers("not-a-token")).status_code == 401
    user = register_user(client, nickname="Meera")
    me = client.get("/me", headers=auth_headers(user["access_token"]))
    assert me.status_code == 200
    assert me.json()["nickname"] == "Meera"
    assert me.json()["onboarding_complete"] is False


def test_update_profile_language_and_goals(client):
    user = register_user(client, nickname="Kiran")
    headers = auth_headers(user["access_token"])
    updated = client.patch("/me", headers=headers, json={"language": "hinglish", "goals": ["speaking", " speaking ", "social"]})
    assert updated.status_code == 200
    assert updated.json()["language"] == "hinglish"
    assert updated.json()["goals"] == ["speaking", "social"]
    assert client.patch("/me", headers=headers, json={"language": "de"}).status_code == 422


def test_quiz_questions_localized(client):
    user = register_user(client, nickname="Neha", language="hi")
    headers = auth_headers(user["access_token"])
    default = client.get("/quiz/questions", headers=headers).json()
    assert [q["id"] for q in default] == ["speaking", "family", "social", "saying_no", "exam_pressure"]
    assert any("\u0900" <= ch <= "\u097f" for ch in default[0]["text"])
    english = client.get("/quiz/questions?lang=en", headers=headers).json()
    assert english[0]["text"] == "I feel confident speaking in class."
    hinglish = client.get("/quiz/questions?lang=hinglish", headers=headers).json()
    assert "Main class" in hinglish[0]["text"]
    assert client.get("/quiz/questions").status_code == 401


def test_assessment_flow_and_onboarding_complete(client):
    user = register_user(client, nickname="Dev")
    headers = auth_headers(user["access_token"])
    created = client.post("/assessments", headers=headers, json={"answers": QUIZ_ANSWERS})
    assert created.status_code == 201
    body = created.json()
    assert body["total"] == 12
    assert body["speaking"] == 2 and body["saying_no"] == 4
    assert client.get("/me", headers=headers).json()["onboarding_complete"] is True
    listed = client.get("/assessments", headers=headers).json()
    assert len(listed) == 1
    assert listed[0]["total"] == 12


def test_assessment_validation(client):
    user = register_user(client, nickname="Isha")
    headers = auth_headers(user["access_token"])
    missing = {"speaking": 2, "family": 3, "social": 1, "saying_no": 4}
    assert client.post("/assessments", headers=headers, json={"answers": missing}).status_code == 422
    out_of_range = {**QUIZ_ANSWERS, "speaking": 6}
    assert client.post("/assessments", headers=headers, json={"answers": out_of_range}).status_code == 422
    low = {**QUIZ_ANSWERS, "speaking": 0}
    assert client.post("/assessments", headers=headers, json={"answers": low}).status_code == 422


def test_export_and_delete_account(client):
    user = register_user(client, nickname="Tara", pin="1357")
    headers = auth_headers(user["access_token"])
    client.post("/assessments", headers=headers, json={"answers": QUIZ_ANSWERS})
    client.post("/journal", headers=headers, json={"text": "I asked a question today.", "mood": "calm"})
    today = client.get("/challenges/today", headers=headers).json()["challenge"]
    client.post(f"/challenges/{today['challenge_id']}/start", headers=headers, json={"fear_before": 5})
    completed = client.post(
        f"/challenges/{today['challenge_id']}/complete", headers=headers, json={"fear_after": 3}
    )
    assert completed.status_code == 200
    exported = client.get("/me/export", headers=headers)
    assert exported.status_code == 200
    assert "attachment" in exported.headers["content-disposition"]
    body = exported.json()
    assert body["user"]["nickname"] == "Tara"
    assert len(body["assessments"]) == 1
    assert body["journal_entries"][0]["text"] == "I asked a question today."
    assert body["streak"]["last_active_date"] is not None
    assert "pin_hash" not in str(body)

    assert client.request("DELETE", "/me", headers=headers, json={"pin": "0000"}).status_code == 403
    deleted = client.request("DELETE", "/me", headers=headers, json={"pin": "1357"})
    assert deleted.status_code == 204
    assert client.get("/me", headers=headers).status_code == 401
    assert client.post("/auth/login", json={"nickname": "Tara", "pin": "1357"}).status_code == 401
