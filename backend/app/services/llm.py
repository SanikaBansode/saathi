"""LLM adapter: a mock client (default, no network) and an OpenAI-compatible client.

Both share the same async interface. If the real provider fails, calls fall back
to the mock client so the product stays usable.
"""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from typing import Any

import httpx

from app.config import get_settings
from app.services.data_loader import loc, roleplay_intents_data, scenario_title

logger = logging.getLogger("mindcare.llm")


def _t(lang: str, en: str, hi: str, hinglish: str) -> str:
    return {"en": en, "hi": hi, "hinglish": hinglish}.get(lang, en)


# ---------- Offline intent detection for roleplay replies ----------
# The mock client cannot think, but it must read the student's message. Clear
# short intents get a fitting in-character reply and do not move the scripted
# scene forward. Unclear text (for example "kjkjp") gets a request to repeat.
_GREETING_WORDS = {"hi", "hii", "hiii", "hello", "helo", "hey", "namaste", "namaskar", "yo"}
_THANKS_WORDS = {"thanks", "thank", "thanku", "thx", "ty", "dhanyavad", "dhanyawad", "shukriya"}
_SORRY_WORDS = {"sorry", "sry", "maaf", "maafi", "apologies"}
_AGREE_WORDS = {
    "yes",
    "yeah",
    "yep",
    "yup",
    "haan",
    "han",
    "ha",
    "ok",
    "okay",
    "sure",
    "done",
    "theek",
    "thik",
    "bilkul",
    "fine",
    "ji",
}
_QUESTION_WORDS = {"what", "why", "how", "when", "where", "who", "which", "kya", "kyun", "kyon", "kaise", "kab", "kahan", "kaha"}
_QUESTION_STARTS = ("can you", "could you", "will you", "do you", "are you", "did you")
_MASH_WORDS = {"asdf", "asdfg", "asdfgh", "qwerty", "qwert", "zxcv", "zxcvb", "hjkl", "sdfg", "dfgh", "fghj", "ghjk"}
_VOWELS = "aeiou"
_WORD_RE = re.compile(r"[a-z\u0900-\u097f]+")


def _tokens(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


def _is_devanagari(token: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in token)


def _latin_token_is_unclear(token: str) -> bool:
    if token in {"i", "a", "o", "u"}:
        return False
    if token in _MASH_WORDS:
        return True
    if not any(ch in _VOWELS for ch in token):
        return True
    if re.search(r"[aeiou]{4,}", token):
        return True
    ratio = sum(ch in _VOWELS for ch in token) / len(token)
    return len(token) >= 3 and ratio > 0.8


def _is_unclear(text: str) -> bool:
    tokens = _tokens(text)
    if not tokens:
        return True
    if any(_is_devanagari(token) and len(token) >= 2 for token in tokens):
        return False
    latin = [token for token in tokens if not _is_devanagari(token)]
    return bool(latin) and all(_latin_token_is_unclear(token) for token in latin)


def _is_pure(tokens: list[str], words: set[str], filler: set[str]) -> bool:
    return bool(tokens) and any(token in words for token in tokens) and all(
        token in words or token in filler for token in tokens
    )


def _detect_intent(text: str) -> str | None:
    cleaned = text.strip().lower()
    if not cleaned:
        return "unclear"
    if _is_unclear(cleaned):
        return "unclear"
    tokens = _tokens(cleaned)
    if len(tokens) <= 4 and _is_pure(tokens, _GREETING_WORDS, {"there", "yaar", "bhai", "ji"}):
        return "greeting"
    if _is_pure(tokens, _THANKS_WORDS, {"so", "very", "much", "a", "lot", "you", "u", "yaar", "bhai", "ji"}):
        return "thanks"
    if _is_pure(tokens, _SORRY_WORDS, {"so", "very", "much", "i", "am", "you", "for", "that", "it", "yaar", "bhai", "ji"}):
        return "sorry"
    if len(tokens) <= 6 and _is_pure(
        tokens, _AGREE_WORDS, {"i", "will", "do", "it", "yaar", "bhai", "ji", "hai", "ho", "karunga", "karungi"}
    ):
        return "agree"
    if "?" in cleaned or any(word in _QUESTION_WORDS for word in tokens) or cleaned.startswith(_QUESTION_STARTS):
        return "question"
    return None


def _intent_reply(
    scenario_id: str,
    intent: str,
    lang: str,
    messages: list[dict[str, str]],
    scripted: list[str],
) -> str:
    data = roleplay_intents_data()
    entry = data.get("scenarios", {}).get(scenario_id, {}).get(intent) or data["shared"][intent]
    options = entry.get(lang) or entry["en"]
    off_script = sum(1 for m in messages if m["role"] == "assistant" and m["content"] not in scripted)
    return options[off_script % len(options)]


class LLMClient:
    """Base interface for chat helpers used by roleplay, reframe and safety."""

    name = "base"
    is_mock = False
    supports_safety = True

    async def roleplay_reply(
        self,
        scenario: dict[str, Any],
        difficulty: str,
        messages: list[dict[str, str]],
        user_text: str,
        lang: str = "en",
    ) -> str:
        raise NotImplementedError

    async def roleplay_feedback(
        self,
        scenario: dict[str, Any],
        difficulty: str,
        messages: list[dict[str, str]],
        lang: str = "en",
    ) -> dict[str, Any]:
        raise NotImplementedError

    async def suggest_balanced_thought(self, thought: str, evidence: str, lang: str = "en") -> str:
        raise NotImplementedError

    async def classify_safety(self, text: str) -> str:
        raise NotImplementedError


class MockLLMClient(LLMClient):
    """Deterministic, offline client. Uses scripted scenario replies and templates."""

    name = "mock"
    is_mock = True
    supports_safety = False

    async def roleplay_reply(
        self,
        scenario: dict[str, Any],
        difficulty: str,
        messages: list[dict[str, str]],
        user_text: str,
        lang: str = "en",
    ) -> str:
        replies = scenario["difficulties"][difficulty]["replies"]
        language_replies = replies.get(lang) or replies["en"]
        intent = _detect_intent(user_text)
        if intent is not None:
            return _intent_reply(scenario["id"], intent, lang, messages, language_replies)
        # Count only scripted character lines, so off-script replies do not skip the scene.
        script_index = sum(
            1 for m in messages if m["role"] == "assistant" and m["content"] in language_replies
        )
        index = min(script_index, len(language_replies) - 1)
        return language_replies[index]

    async def roleplay_feedback(
        self,
        scenario: dict[str, Any],
        difficulty: str,
        messages: list[dict[str, str]],
        lang: str = "en",
    ) -> dict[str, Any]:
        user_messages = [m["content"] for m in messages if m["role"] == "user"]
        count = len(user_messages)
        words = sum(len(m.split()) for m in user_messages)
        used_i = any(" i " in f" {m.lower()} " or m.lower().startswith("i ") for m in user_messages)
        asked_question = any("?" in m for m in user_messages)
        character = scenario["character"]

        strengths: list[str] = []
        improvements: list[str] = []
        try_saying: list[str] = []

        if count >= 3:
            strengths.append(
                _t(
                    lang,
                    f"You stayed in the conversation for {count} turns and kept going even when it felt hard.",
                    f"आपने {count} बार बात की और मुश्किल लगने पर भी बातचीत जारी रखी।",
                    f"Aapne {count} turns tak baat ki aur mushkil lagne par bhi conversation continue rakhi.",
                )
            )
        else:
            strengths.append(
                _t(
                    lang,
                    "You started the conversation. Starting is the hardest step.",
                    "आपने बातचीत शुरू की। शुरुआत करना सबसे कठिन कदम है।",
                    "Aapne conversation start ki. Shuru karna sabse mushkil step hai.",
                )
            )
        if words >= 12:
            strengths.append(
                _t(
                    lang,
                    "You gave details instead of one-word answers, so the other person could respond.",
                    "आपने एक शब्द के जवाब की जगह बात समझाई, इसलिए सामने वाले को जवाब देना आसान हुआ।",
                    "Aapne one-word answers ki jagah details di, isliye doosre ko respond karna easy hua.",
                )
            )
        if used_i:
            strengths.append(
                _t(
                    lang,
                    "You used 'I' statements to share your own view clearly.",
                    "आपने अपनी बात साफ रखने के लिए 'मैं' का इस्तेमाल किया।",
                    "Aapne apni baat clear rakhne ke liye 'I' statements use kiye.",
                )
            )
        if asked_question:
            strengths.append(
                _t(
                    lang,
                    "You asked a question, which kept the other person involved.",
                    "आपने सवाल पूछा, जिससे सामने वाला भी बात में जुड़ा।",
                    "Aapne sawaal poochha, jisse doosra bhi conversation mein juda.",
                )
            )

        improvements.append(
            _t(
                lang,
                f"Next time, try one short sentence first and then pause, so {character} can reply.",
                f"अगली बार पहले एक छोटा वाक्य कहें और फिर रुकें, ताकि {character} जवाब दे सकें।",
                f"Next time pehle ek chhota sentence bolo aur phir ruko, taaki {character} reply kar sakein.",
            )
        )
        improvements.append(
            _t(
                lang,
                "Keep your tone steady. A calm voice shows confidence even when you feel nervous.",
                "अपनी आवाज़ स्थिर रखें। घबराहट में भी शांत आवाज़ आत्मविश्वास दिखाती है।",
                "Apni awaaz steady rakho. Nervousness mein bhi calm voice confidence dikhati hai.",
            )
        )

        try_saying.append(loc(scenario["sample_sentence"], lang))
        try_saying.append(
            _t(
                lang,
                "Can you tell me more about that?",
                "क्या आप इसके बारे में और बता सकते हैं?",
                "Kya aap is baare mein thoda aur bata sakte ho?",
            )
        )

        title = scenario_title(scenario, lang)
        summary = _t(
            lang,
            f"You practised '{title}' with {character} for {count} "
            f"{'turn' if count == 1 else 'turns'}. You spoke up, and that is real practice. "
            "Read the tips below and try the scene again when you feel ready.",
            f"आपने {character} के साथ '{title}' का अभ्यास {count} बार किया। आपने बोला, और यही असली अभ्यास है। नीचे दिए सुझाव पढ़ें और तैयार होने पर फिर कोशिश करें।",
            f"Aapne {character} ke saath '{title}' ki practice {count} turns tak ki. Aapne bola, aur yahi asli practice hai. Neeche diye tips padho aur ready ho toh phir try karo.",
        )
        return {
            "summary": summary,
            "strengths": strengths[:4],
            "improvements": improvements,
            "try_saying": try_saying,
        }

    async def suggest_balanced_thought(self, thought: str, evidence: str, lang: str = "en") -> str:
        short_thought = thought.strip().rstrip(".")
        if evidence.strip():
            return _t(
                lang,
                f"\"{short_thought}\" is one thought, not the whole truth. Looking at the evidence, "
                "I can choose a fairer thought: this is one moment, and I can take one small step from here.",
                f"\"{short_thought}\" सिर्फ एक विचार है, पूरी सच्चाई नहीं। सबूतों को देखकर मैं एक निष्पक्ष विचार चुन सकता/सकती हूँ: यह एक पल है, और मैं यहाँ से एक छोटा कदम ले सकता/सकती हूँ।",
                f"\"{short_thought}\" sirf ek thought hai, poori sachhai nahi. Evidence dekhkar main ek fair thought choose kar sakta/sakti hoon: yeh ek moment hai, aur main yahan se ek chhota step le sakta/sakti hoon.",
            )
        return _t(
            lang,
            f"\"{short_thought}\" is one thought, not a fact. I can test it: what is one fact for it, "
            "and one fact against it? Then I can choose a kinder, balanced thought.",
            f"\"{short_thought}\" एक विचार है, तथ्य नहीं। मैं इसे परख सकता/सकती हूँ: इसके पक्ष में एक तथ्य और खिलाफ़ एक तथ्य क्या है? फिर मैं एक नरम, संतुलित विचार चुन सकता/सकती हूँ।",
            f"\"{short_thought}\" ek thought hai, fact nahi. Main ise test kar sakta/sakti hoon: iske favour mein ek fact aur against mein ek fact kya hai? Phir main ek kinder, balanced thought choose kar sakta/sakti hoon.",
        )

    async def classify_safety(self, text: str) -> str:
        # Mock mode has no LLM safety layer. The keyword layer still runs.
        return "SAFE"


class LLMError(RuntimeError):
    """Raised when the remote provider fails or returns an unusable reply."""


class OpenAICompatibleClient(LLMClient):
    """Any OpenAI-compatible /chat/completions endpoint."""

    name = "openai"
    is_mock = False
    supports_safety = True

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.llm_api_key
        self.base_url = settings.llm_base_url.rstrip("/")
        self.model = settings.llm_model
        self.timeout = settings.llm_timeout_seconds
        self.temperature = settings.llm_temperature
        self._fallback = MockLLMClient()

    async def _chat(self, system: str, messages: list[dict[str, str]], max_tokens: int = 350) -> str:
        if not self.api_key:
            raise LLMError("LLM_API_KEY is empty")
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, *messages],
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise LLMError("Empty LLM reply")
            return content.strip()
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError(str(exc)) from exc

    @staticmethod
    def _language_name(lang: str) -> str:
        return {"en": "English", "hi": "Hindi (Devanagari script)", "hinglish": "Hinglish (Hindi in Roman script)"}.get(
            lang, "English"
        )

    async def roleplay_reply(
        self,
        scenario: dict[str, Any],
        difficulty: str,
        messages: list[dict[str, str]],
        user_text: str,
        lang: str = "en",
    ) -> str:
        behaviour = loc(scenario["difficulties"][difficulty]["behaviour"], lang)
        system = (
            "You are a roleplay practice partner in a self-help confidence app for college students in India. "
            f"Play the character '{scenario['character']}'. Setting: {loc(scenario['character_description'], lang)}. "
            f"Student's goal: {loc(scenario['goal'], lang)}. Difficulty style: {behaviour}. "
            "Stay in character. Reply in 1 to 2 short sentences. Do not give therapy, diagnosis or medical advice. "
            f"Reply only in {self._language_name(lang)}."
        )
        try:
            return await self._chat(system, messages[-16:], max_tokens=120)
        except LLMError as exc:
            logger.warning("LLM roleplay reply failed, using mock fallback: %s", exc)
            return await self._fallback.roleplay_reply(scenario, difficulty, messages, user_text, lang)

    async def roleplay_feedback(
        self,
        scenario: dict[str, Any],
        difficulty: str,
        messages: list[dict[str, str]],
        lang: str = "en",
    ) -> dict[str, Any]:
        system = (
            "You are a supportive confidence coach for a college student in India. Give short, kind feedback on a "
            "roleplay practice. Do not diagnose or give medical advice. Reply with JSON only, with keys: "
            "summary (string), strengths (array of 2 to 4 short strings), improvements (array of 2 short strings), "
            f"try_saying (array of 2 short example sentences). Use {self._language_name(lang)}."
        )
        transcript = "\n".join(f"{m['role']}: {m['content']}" for m in messages)
        user_prompt = (
            f"Scenario: {scenario_title(scenario, lang)} with {scenario['character']}. "
            f"Difficulty: {difficulty}.\nTranscript:\n{transcript}"
        )
        try:
            raw = await self._chat(system, [{"role": "user", "content": user_prompt}], max_tokens=450)
            data = _extract_json(raw)
            if not isinstance(data, dict):
                raise LLMError("Feedback JSON is not an object")
            feedback = {
                "summary": str(data.get("summary", "")).strip(),
                "strengths": [str(x) for x in data.get("strengths", []) if str(x).strip()][:4],
                "improvements": [str(x) for x in data.get("improvements", []) if str(x).strip()][:3],
                "try_saying": [str(x) for x in data.get("try_saying", []) if str(x).strip()][:3],
            }
            if not feedback["summary"] or not feedback["strengths"]:
                raise LLMError("Feedback JSON is incomplete")
            return feedback
        except LLMError as exc:
            logger.warning("LLM roleplay feedback failed, using mock fallback: %s", exc)
            return await self._fallback.roleplay_feedback(scenario, difficulty, messages, lang)

    async def suggest_balanced_thought(self, thought: str, evidence: str, lang: str = "en") -> str:
        system = (
            "You help a college student in India reframe a harsh self-thought. Write one short, kind, realistic "
            "balanced thought (max 35 words). Do not diagnose, do not give medical advice, do not use words like "
            f"patient, disorder or diagnosis. Reply with the balanced thought only, in {self._language_name(lang)}."
        )
        user_prompt = f"Negative thought: {thought}\nEvidence the student wrote: {evidence or '(none yet)'}"
        try:
            return await self._chat(system, [{"role": "user", "content": user_prompt}], max_tokens=90)
        except LLMError as exc:
            logger.warning("LLM reframe suggestion failed, using mock fallback: %s", exc)
            return await self._fallback.suggest_balanced_thought(thought, evidence, lang)

    async def classify_safety(self, text: str) -> str:
        system = (
            "You are a safety classifier for a student self-help app. Classify the message as one of: "
            "SAFE (no sign of risk), DISTRESS (strong sadness, hopelessness or loneliness, no clear risk of harm), "
            "CRISIS (possible risk of suicide or self-harm, or a wish to die). Reply with exactly one word: "
            "SAFE, DISTRESS or CRISIS."
        )
        try:
            answer = (await self._chat(system, [{"role": "user", "content": text}], max_tokens=5)).upper()
        except LLMError as exc:
            logger.warning("LLM safety classification failed, keyword result kept: %s", exc)
            return "SAFE"
        for level in ("CRISIS", "DISTRESS", "SAFE"):
            if level in answer:
                return level
        return "SAFE"


def _extract_json(raw: str) -> Any:
    import json

    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise LLMError("No JSON object in reply")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise LLMError("Invalid JSON in reply") from exc


@lru_cache(maxsize=1)
def get_llm() -> LLMClient:
    settings = get_settings()
    if settings.llm_provider == "openai":
        if settings.llm_api_key.strip():
            return OpenAICompatibleClient()
        logger.warning("LLM_PROVIDER=openai but LLM_API_KEY is empty. Using offline mock client.")
    return MockLLMClient()
