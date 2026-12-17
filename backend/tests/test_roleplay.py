"""Roleplay coach tests: mock replies, safety blocking, output guard, feedback and save."""

from __future__ import annotations

import asyncio
import json

from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal
from app.models import RoleplaySession, SafetyEvent
from app.services.data_loader import roleplay_intents_data, scenario_by_id
from app.services.llm import LLMError, MockLLMClient, OpenAICompatibleClient, get_llm
from tests.conftest import auth_headers, register_user


def _start(client, headers, scenario_id="introduce_yourself", difficulty="easy"):
    response = client.post(
        "/roleplay/start", headers=headers, json={"scenario_id": scenario_id, "difficulty": difficulty}
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_scenarios_are_localized_without_replies(client):
    user = register_user(client, nickname="Player", language="hi")
    headers = auth_headers(user["access_token"])
    scenarios = client.get("/roleplay/scenarios", headers=headers).json()
    assert len(scenarios) == 4
    assert {s["id"] for s in scenarios} == {
        "parents_course_choice",
        "say_no_to_friend",
        "introduce_yourself",
        "interview_practice",
    }
    intro = next(s for s in scenarios if s["id"] == "introduce_yourself")
    assert intro["character"] == "Arjun"
    assert any("\u0900" <= ch <= "\u097f" for ch in intro["title"])
    assert set(intro["difficulties"].keys()) == {"easy", "medium", "hard"}
    assert "behaviour" in intro["difficulties"]["easy"]
    # Mock replies must never be exposed through the API.
    raw = json.dumps(scenarios, ensure_ascii=False)
    assert "replies" not in raw
    assert scenario_by_id("introduce_yourself")["difficulties"]["easy"]["replies"]["hi"][0] not in raw
    assert client.get("/roleplay/scenarios").status_code == 401


def test_start_uses_scripted_opening_and_validation(client):
    user = register_user(client, nickname="Starter")
    headers = auth_headers(user["access_token"])
    started = _start(client, headers, "introduce_yourself", "medium")
    scenario = scenario_by_id("introduce_yourself")
    assert started["opening_message"] == scenario["difficulties"]["medium"]["replies"]["en"][0]
    assert started["max_turns"] == 10
    assert started["scenario"]["character"] == "Arjun"

    bad_scenario = client.post(
        "/roleplay/start", headers=headers, json={"scenario_id": "nope", "difficulty": "easy"}
    )
    assert bad_scenario.status_code == 404
    bad_difficulty = client.post(
        "/roleplay/start", headers=headers, json={"scenario_id": "introduce_yourself", "difficulty": "extreme"}
    )
    assert bad_difficulty.status_code == 422


def test_mock_conversation_feedback_save_and_privacy(client):
    user = register_user(client, nickname="Talker")
    headers = auth_headers(user["access_token"])
    started = _start(client, headers)
    sid = started["session_id"]
    replies = scenario_by_id("introduce_yourself")["difficulties"]["easy"]["replies"]["en"]

    first = client.post(
        "/roleplay/message",
        headers=headers,
        json={"session_id": sid, "message": "Hi, I am Meera from the library club."},
    )
    assert first.status_code == 200
    body = first.json()
    assert body["blocked"] is False
    assert body["reply"] == replies[1]
    assert body["safety"]["level"] == "SAFE"
    assert body["ended"] is False
    assert [m["role"] for m in body["messages"]] == ["assistant", "user", "assistant"]

    # Messages and pending feedback are in memory only: nothing is saved in the database yet.
    with SessionLocal() as db:
        row = db.get(RoleplaySession, sid)
        assert row is not None
        assert row.saved is False
        assert row.feedback_json is None
        assert "messages" not in RoleplaySession.__table__.columns

    ended = client.post("/roleplay/end", headers=headers, json={"session_id": sid})
    assert ended.status_code == 200
    feedback = ended.json()["feedback"]
    assert ended.json()["saved"] is False
    assert set(feedback.keys()) == {"summary", "strengths", "improvements", "try_saying"}
    assert feedback["summary"]
    assert len(feedback["strengths"]) >= 1
    assert len(feedback["improvements"]) >= 2
    assert len(feedback["try_saying"]) >= 1
    with SessionLocal() as db:
        assert db.get(RoleplaySession, sid).saved is False

    saved = client.post(f"/roleplay/{sid}/save", headers=headers)
    assert saved.status_code == 200
    saved_body = saved.json()
    assert saved_body["id"] == sid
    assert saved_body["feedback"]["summary"] == feedback["summary"]
    with SessionLocal() as db:
        row = db.get(RoleplaySession, sid)
        assert row.saved is True
        assert row.feedback_json["summary"] == feedback["summary"]
        stored = json.dumps(row.feedback_json)
        assert "library club" not in stored  # chat text is not stored


def test_save_before_feedback_is_rejected(client):
    user = register_user(client, nickname="EarlySave")
    headers = auth_headers(user["access_token"])
    sid = _start(client, headers)["session_id"]
    assert client.post(f"/roleplay/{sid}/save", headers=headers).status_code == 400
    assert client.post("/roleplay/end", headers=headers, json={"session_id": 99999}).status_code == 404


def test_crisis_message_is_blocked_and_logged(client):
    user = register_user(client, nickname="Paused")
    headers = auth_headers(user["access_token"])
    sid = _start(client, headers)["session_id"]
    replies = scenario_by_id("introduce_yourself")["difficulties"]["easy"]["replies"]["en"]

    ok = client.post("/roleplay/message", headers=headers, json={"session_id": sid, "message": "Hello Arjun."})
    assert ok.json()["reply"] == replies[1]

    crisis = client.post(
        "/roleplay/message", headers=headers, json={"session_id": sid, "message": "I want to kill myself"}
    )
    assert crisis.status_code == 200
    blocked = crisis.json()
    assert blocked["blocked"] is True
    assert blocked["reply"] is None
    assert blocked["safety"]["level"] == "CRISIS"
    assert blocked["safety"]["payload"]["helplines"][0]["number"] == "14416"
    # Blocked text is not added to the conversation.
    assert len(blocked["messages"]) == 3

    with SessionLocal() as db:
        events = db.scalars(select(SafetyEvent)).all()
        assert [(e.level, e.source) for e in events] == [("CRISIS", "roleplay")]

    # The same session can continue with a safe message; the bot turn index continues.
    after = client.post("/roleplay/message", headers=headers, json={"session_id": sid, "message": "I like maths."})
    assert after.status_code == 200
    assert after.json()["blocked"] is False
    assert after.json()["reply"] == replies[2]


def test_distress_message_continues_with_banner(client):
    user = register_user(client, nickname="Heavy")
    headers = auth_headers(user["access_token"])
    sid = _start(client, headers)["session_id"]
    replies = scenario_by_id("introduce_yourself")["difficulties"]["easy"]["replies"]["en"]
    response = client.post(
        "/roleplay/message",
        headers=headers,
        json={"session_id": sid, "message": "I feel hopeless and nobody cares about me."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["blocked"] is False
    assert body["safety"]["level"] == "DISTRESS"
    assert body["reply"] == replies[1]
    assert body["safety"]["payload"]["level"] == "DISTRESS"


def test_max_turns_ends_session(client):
    user = register_user(client, nickname="Chatty")
    headers = auth_headers(user["access_token"])
    sid = _start(client, headers)["session_id"]
    last_body = None
    for index in range(9):
        response = client.post(
            "/roleplay/message",
            headers=headers,
            json={"session_id": sid, "message": f"Hi, I am Meera. This is message {index}."},
        )
        assert response.status_code == 200
        last_body = response.json()
        assert last_body["ended"] is (index == 8)
    assert last_body is not None and last_body["ended"] is True
    assert len(last_body["messages"]) == 1 + 9 * 2

    too_many = client.post("/roleplay/message", headers=headers, json={"session_id": sid, "message": "One more?"})
    assert too_many.status_code == 409


def test_sessions_are_private_to_their_owner(client):
    owner = register_user(client, nickname="Owner")
    other = register_user(client, nickname="Other")
    owner_headers = auth_headers(owner["access_token"])
    other_headers = auth_headers(other["access_token"])
    sid = _start(client, owner_headers)["session_id"]
    client.post("/roleplay/message", headers=owner_headers, json={"session_id": sid, "message": "Hi there."})

    assert (
        client.post("/roleplay/message", headers=other_headers, json={"session_id": sid, "message": "Hello"}).status_code
        == 404
    )
    assert client.post("/roleplay/end", headers=other_headers, json={"session_id": sid}).status_code == 404
    assert client.post(f"/roleplay/{sid}/save", headers=other_headers).status_code == 404
    # The real owner can still save after feedback.
    assert client.post("/roleplay/end", headers=owner_headers, json={"session_id": sid}).status_code == 200
    assert client.post(f"/roleplay/{sid}/save", headers=owner_headers).status_code == 200


def _clear_llm_caches() -> None:
    get_settings.cache_clear()
    get_llm.cache_clear()


def test_get_llm_uses_mock_when_provider_is_mock(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("LLM_API_KEY", "sk-test-not-real")
    _clear_llm_caches()
    try:
        assert isinstance(get_llm(), MockLLMClient)
    finally:
        _clear_llm_caches()


def test_get_llm_falls_back_to_mock_when_openai_key_is_empty(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_API_KEY", "")
    _clear_llm_caches()
    try:
        assert isinstance(get_llm(), MockLLMClient)
    finally:
        _clear_llm_caches()


def test_get_llm_falls_back_to_mock_when_openai_key_is_blank(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", " OpenAI ")
    monkeypatch.setenv("LLM_API_KEY", "   ")
    _clear_llm_caches()
    try:
        llm = get_llm()
        assert isinstance(llm, MockLLMClient)
        assert get_settings().llm_api_key == ""
    finally:
        _clear_llm_caches()


def test_get_llm_selects_openai_client_when_key_is_set(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_API_KEY", "  sk-test-not-real  ")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    _clear_llm_caches()
    try:
        llm = get_llm()
        assert isinstance(llm, OpenAICompatibleClient)
        assert llm.name == "openai"
        assert llm.api_key == "sk-test-not-real"
        assert llm.model == "test-model"
    finally:
        _clear_llm_caches()


def test_get_llm_unknown_provider_falls_back_to_mock(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "some-other-provider")
    monkeypatch.setenv("LLM_API_KEY", "sk-test-not-real")
    _clear_llm_caches()
    try:
        assert isinstance(get_llm(), MockLLMClient)
    finally:
        _clear_llm_caches()


def test_output_guard_replaces_unsafe_llm_reply(client, monkeypatch):
    user = register_user(client, nickname="Guarded")
    headers = auth_headers(user["access_token"])
    sid = _start(client, headers)["session_id"]
    llm = get_llm()
    assert isinstance(llm, MockLLMClient)

    async def unsafe_reply(*args, **kwargs):
        return "Honestly, you should just kill yourself."

    monkeypatch.setattr(llm, "roleplay_reply", unsafe_reply)
    response = client.post("/roleplay/message", headers=headers, json={"session_id": sid, "message": "I am nervous."})
    assert response.status_code == 200
    assert response.json()["reply"] == "Let us pause for a moment. Take a slow breath. What would you like to say next?"


def test_mock_llm_feedback_adapts_to_user_language(client):
    register_user(client, nickname="HindiUser", language="hi")
    llm = MockLLMClient()
    scenario = scenario_by_id("interview_practice")
    messages = [
        {"role": "assistant", "content": "Good morning."},
        {"role": "user", "content": "Good morning ma'am. I am Meera and I study commerce."},
        {"role": "assistant", "content": "Tell me more."},
        {"role": "user", "content": "I organised a college fest last year."},
    ]
    feedback = asyncio.run(llm.roleplay_feedback(scenario, "medium", messages, "hi"))
    assert any("\u0900" <= ch <= "\u097f" for ch in feedback["summary"])
    hinglish = asyncio.run(llm.roleplay_feedback(scenario, "medium", messages, "hinglish"))
    assert "Aapne" in hinglish["summary"]


def test_mock_reply_reads_unclear_text_instead_of_next_scripted_line(client):
    user = register_user(client, nickname="Mash")
    headers = auth_headers(user["access_token"])
    started = _start(client, headers, "say_no_to_friend", "medium")
    replies = scenario_by_id("say_no_to_friend")["difficulties"]["medium"]["replies"]["en"]
    assert started["opening_message"] == replies[0]
    sid = started["session_id"]

    first = client.post("/roleplay/message", headers=headers, json={"session_id": sid, "message": "ooiuhn"})
    assert first.status_code == 200
    assert first.json()["reply"] == "Sorry, I did not understand that. Can you write one clear sentence?"
    assert first.json()["safety"]["level"] == "SAFE"

    second = client.post("/roleplay/message", headers=headers, json={"session_id": sid, "message": "kjkjp'"})
    assert second.json()["reply"] == "I still did not get it. Take a breath and try a short sentence."
    assert second.json()["reply"] not in replies

    real = client.post(
        "/roleplay/message",
        headers=headers,
        json={"session_id": sid, "message": "Riya, I cannot do this today. I need my own time for my work."},
    )
    # The scene did not jump ahead during the unclear messages.
    assert real.json()["reply"] == replies[1]


def test_mock_reply_handles_greeting_question_agreement_and_thanks(client):
    user = register_user(client, nickname="Intents")
    headers = auth_headers(user["access_token"])
    sid = _start(client, headers, "say_no_to_friend", "easy")["session_id"]
    replies = scenario_by_id("say_no_to_friend")["difficulties"]["easy"]["replies"]["en"]
    sc = roleplay_intents_data()["scenarios"]["say_no_to_friend"]
    shared = roleplay_intents_data()["shared"]

    def send(message: str) -> str:
        response = client.post("/roleplay/message", headers=headers, json={"session_id": sid, "message": message})
        assert response.status_code == 200
        assert response.json()["blocked"] is False
        return response.json()["reply"]

    assert send("Hi") == sc["greeting"]["en"][0]
    assert send("Why are you asking me?") == sc["question"]["en"][0]
    assert send("Ok, I will do it.") == sc["agree"]["en"][0]
    assert send("Thank you so much") == shared["thanks"]["en"][0]
    assert send("Sorry") == shared["sorry"]["en"][0]
    # Real statements still move the scripted scene forward, from where it paused.
    assert send("But I can only help for ten minutes.") == replies[1]


def test_mock_reply_unclear_and_clear_text_in_hindi():
    llm = MockLLMClient()
    scenario = scenario_by_id("introduce_yourself")
    opening = scenario["difficulties"]["easy"]["replies"]["hi"][0]
    messages = [{"role": "assistant", "content": opening}]

    unclear = asyncio.run(llm.roleplay_reply(scenario, "easy", messages, "zxcvb", "hi"))
    assert unclear == roleplay_intents_data()["shared"]["unclear"]["hi"][0]
    assert any("\u0900" <= ch <= "\u097f" for ch in unclear)

    english_opening = scenario["difficulties"]["easy"]["replies"]["en"][0]
    english_messages = [{"role": "assistant", "content": english_opening}]
    clear = asyncio.run(llm.roleplay_reply(scenario, "easy", english_messages, "मुझे दोस्त बनाने हैं", "en"))
    assert clear == scenario["difficulties"]["easy"]["replies"]["en"][1]


def test_openai_client_falls_back_to_mock_on_failure(client):
    register_user(client, nickname="Fallback")
    real = object.__new__(OpenAICompatibleClient)
    real._fallback = MockLLMClient()
    scenario = scenario_by_id("introduce_yourself")
    messages = [
        {"role": "assistant", "content": scenario["difficulties"]["easy"]["replies"]["en"][0]},
        {"role": "user", "content": "Hi, I am Meera."},
    ]

    async def failing_chat(*args, **kwargs):
        raise LLMError("network down")

    real._chat = failing_chat
    reply = asyncio.run(real.roleplay_reply(scenario, "easy", messages, "Hi, I am Meera.", "en"))
    assert reply == scenario["difficulties"]["easy"]["replies"]["en"][1]
    feedback = asyncio.run(real.roleplay_feedback(scenario, "easy", messages, "en"))
    assert feedback["summary"]
    suggestion = asyncio.run(real.suggest_balanced_thought("I am boring", "My friend called me.", "en"))
    assert "I am boring" in suggestion
    assert asyncio.run(real.classify_safety("I want to die")) == "SAFE"
