"""Load static JSON data files once and localize them."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from app.config import DATA_DIR

SUPPORTED_LANGUAGES = ("en", "hi", "hinglish")


def _load(name: str) -> Any:
    with open(DATA_DIR / name, encoding="utf-8") as handle:
        return json.load(handle)


@lru_cache(maxsize=1)
def quiz_questions() -> list[dict[str, Any]]:
    return _load("quiz_questions.json")


@lru_cache(maxsize=1)
def challenges_data() -> list[dict[str, Any]]:
    return _load("challenges_30day.json")


@lru_cache(maxsize=1)
def affirmations() -> list[dict[str, Any]]:
    return _load("affirmations.json")


@lru_cache(maxsize=1)
def reframe_examples() -> list[dict[str, Any]]:
    return _load("reframe_examples.json")


@lru_cache(maxsize=1)
def crisis_data() -> dict[str, Any]:
    return _load("crisis_keywords.json")


@lru_cache(maxsize=1)
def scenarios_data() -> dict[str, Any]:
    return _load("scenarios.json")


@lru_cache(maxsize=1)
def roleplay_intents_data() -> dict[str, Any]:
    return _load("roleplay_intents.json")


@lru_cache(maxsize=1)
def family_checkin_data() -> dict[str, Any]:
    return _load("family_checkin.json")


@lru_cache(maxsize=1)
def family_scripts() -> list[dict[str, Any]]:
    return _load("family_scripts.json")


@lru_cache(maxsize=1)
def lift_actions() -> list[dict[str, Any]]:
    return _load("lift_actions.json")


def all_scenarios() -> list[dict[str, Any]]:
    return list(scenarios_data()["scenarios"])


def scenario_by_id(scenario_id: str) -> dict[str, Any] | None:
    for scenario in all_scenarios():
        if scenario["id"] == scenario_id:
            return scenario
    return None


def loc(value: Any, lang: str) -> Any:
    """Pick a localized value. `value` can be a dict keyed by language, or plain text."""
    if isinstance(value, dict):
        if lang in value:
            return value[lang]
        if "en" in value:
            return value["en"]
        return next(iter(value.values()), "")
    return value


def scenario_title(scenario: dict[str, Any], lang: str) -> str:
    return loc(
        {
            "en": scenario["title"],
            "hi": scenario.get("title_hi") or scenario["title"],
            "hinglish": scenario.get("title_hinglish") or scenario["title"],
        },
        lang,
    )


def quiz_question_text(question: dict[str, Any], lang: str) -> str:
    key = {"en": "text_en", "hi": "text_hi", "hinglish": "text_hinglish"}.get(lang, "text_en")
    return question.get(key) or question["text_en"]


def reframe_examples_localized(lang: str) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for item in reframe_examples():
        text = loc(item, lang)
        result.append({"id": item["id"], "negative_thought": text["negative_thought"], "evidence": text["evidence"], "balanced": text["balanced"]})
    return result
