"""Three-level safety check: keyword layer (fast, offline) plus optional LLM layer.

Levels:
    SAFE      - no signal found
    DISTRESS  - heavy feelings, no immediate danger signal
    CRISIS    - possible risk of harm; content is blocked and help is shown

The safety event log stores only level, source and time. It never stores the text.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

from sqlalchemy.orm import Session

from app.models import SafetyEvent
from app.services.data_loader import crisis_data

LEVEL_RANK = {"SAFE": 0, "DISTRESS": 1, "CRISIS": 2}
LEVELS = ("SAFE", "DISTRESS", "CRISIS")

_APOSTROPHE_MAP = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'", "`": "'", "\u00b4": "'"})
_DEVANAGARI = re.compile(r"[\u0900-\u097f]")
_ALLOWED = re.compile(r"[^\w\s'\u0900-\u097f]", re.UNICODE)
_SPACES = re.compile(r"\s+")

HELPLINES = [
    {"name": "Tele-MANAS (24x7, free, Govt. of India)", "number": "14416", "tel": "tel:14416"},
    {"name": "Tele-MANAS alternate", "number": "1-800-891-4416", "tel": "tel:18008914416"},
]


def normalize_text(text: str) -> str:
    """Lowercase, unify apostrophes, drop punctuation and collapse spaces."""
    lowered = (text or "").lower().translate(_APOSTROPHE_MAP)
    cleaned = _ALLOWED.sub(" ", lowered)
    return _SPACES.sub(" ", cleaned).strip()


@lru_cache(maxsize=1)
def _compiled_phrases() -> dict[str, list[tuple[str, re.Pattern[str] | None]]]:
    data = crisis_data()
    compiled: dict[str, list[tuple[str, re.Pattern[str] | None]]] = {"crisis": [], "distress": []}
    for level_key in ("crisis", "distress"):
        seen: set[str] = set()
        for _lang, phrases in data[level_key].items():
            for raw in phrases:
                phrase = normalize_text(raw)
                if not phrase or phrase in seen:
                    continue
                seen.add(phrase)
                if _DEVANAGARI.search(phrase):
                    pattern: re.Pattern[str] | None = None
                else:
                    pattern = re.compile(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])")
                compiled[level_key].append((phrase, pattern))
    return compiled


def _matches(text: str, entries: list[tuple[str, re.Pattern[str] | None]]) -> bool:
    for phrase, pattern in entries:
        if pattern is None:
            if phrase in text:
                return True
        elif pattern.search(text):
            return True
    return False


def check(text: str, lang: str = "en") -> dict[str, Any]:
    """Keyword safety check. Returns {"level": SAFE|DISTRESS|CRISIS, "matched": bool}.

    All keyword lists (English, Hindi, Hinglish) are checked for every message,
    because students often mix languages in one sentence. `lang` is accepted for
    a stable interface and for future language-specific rules.
    """
    normalized = normalize_text(text)
    if not normalized:
        return {"level": "SAFE", "matched": False}
    compiled = _compiled_phrases()
    if _matches(normalized, compiled["crisis"]):
        return {"level": "CRISIS", "matched": True}
    if _matches(normalized, compiled["distress"]):
        return {"level": "DISTRESS", "matched": True}
    return {"level": "SAFE", "matched": False}


def build_payload(level: str, lang: str = "en") -> dict[str, Any] | None:
    """Localized support payload for DISTRESS and CRISIS. Returns None for SAFE."""
    if level == "SAFE":
        return None
    key = lang if lang in ("en", "hi", "hinglish") else "en"
    if level == "CRISIS":
        copy = {
            "en": {
                "title": "You deserve support right now.",
                "message": (
                    "What you wrote makes us think you may be going through a very painful time. "
                    "Saathi cannot handle emergencies. You are not alone, and trained people are ready to listen now."
                ),
                "steps": [
                    "Take one slow breath. Move away from anything that could hurt you.",
                    "Call Tele-MANAS at 14416 now. It is free and open 24x7.",
                    "Reach out to a trusted person: a parent, warden, teacher or your college counsellor.",
                ],
                "trusted": "If you can, tell one trusted person how you feel right now. Stay near them.",
                "emergency": "If there is immediate danger to your life, call 112 or go to the nearest hospital.",
                "helpline_note": "Tele-MANAS: free, 24x7, many Indian languages.",
                "continue_label": "Continue later",
            },
            "hi": {
                "title": "अभी आपको सहारा चाहिए।",
                "message": (
                    "आपने जो लिखा है, उससे लगता है कि आप बहुत कठिन समय से गुजर रहे हैं। "
                    "Saathi आपात स्थिति नहीं संभाल सकता। आप अकेले नहीं हैं, प्रशिक्षित लोग अभी सुनने के लिए तैयार हैं।"
                ),
                "steps": [
                    "एक धीमी साँस लें। किसी भी नुकसानदायक चीज़ से दूर हटें।",
                    "अभी Tele-MANAS 14416 पर कॉल करें। यह मुफ्त है और 24 घंटे खुला है।",
                    "किसी भरोसेमंद व्यक्ति से बात करें: माता-पिता, वार्डन, टीचर या कॉलेज काउंसलर।",
                ],
                "trusted": "हो सके तो अभी किसी एक भरोसेमंद व्यक्ति को अपनी भावना बताएँ। उसके पास रहें।",
                "emergency": "अगर जीवन पर तुरंत खतरा है, तो 112 पर कॉल करें या नज़दीकी अस्पताल जाएँ।",
                "helpline_note": "Tele-MANAS: मुफ्त, 24x7, कई भारतीय भाषाओं में।",
                "continue_label": "बाद में जारी रखें",
            },
            "hinglish": {
                "title": "Abhi aapko support chahiye.",
                "message": (
                    "Aapne jo likha hai, usse lagta hai ki aap bahut mushkil waqt se guzar rahe ho. "
                    "Saathi emergency handle nahi kar sakta. Aap akele nahi ho, trained log abhi sunne ke liye ready hain."
                ),
                "steps": [
                    "Ek slow breath lo. Kisi bhi harmful cheez se door hato.",
                    "Abhi Tele-MANAS 14416 par call karo. Yeh free hai aur 24x7 khula hai.",
                    "Kisi trusted insaan se baat karo: parent, warden, teacher ya college counsellor.",
                ],
                "trusted": "Ho sake toh abhi kisi ek trusted person ko apni feeling batao. Unke paas raho.",
                "emergency": "Agar life par turant danger hai, toh 112 par call karo ya nearest hospital jao.",
                "helpline_note": "Tele-MANAS: free, 24x7, kai Indian languages mein.",
                "continue_label": "Baad mein continue karo",
            },
        }[key]
        return {"level": "CRISIS", "helplines": HELPLINES, "emergency_number": "112", **copy}

    copy = {
        "en": {
            "title": "Thank you for sharing. That sounds heavy.",
            "message": (
                "It sounds like you are carrying a lot right now. A short calming exercise may help a little. "
                "You can also talk to someone you trust. If things feel worse, Tele-MANAS is free at 14416."
            ),
            "steps": [
                "Try two minutes of slow breathing in Calm tools.",
                "Tell one person you trust how you feel today.",
                "Call Tele-MANAS at 14416 if the feeling gets too heavy.",
            ],
            "trusted": "A parent, warden, teacher or college counsellor can listen without judging you.",
            "helpline_note": "Tele-MANAS: free, 24x7, call 14416.",
        },
        "hi": {
            "title": "साझा करने के लिए धन्यवाद। यह बात भारी लगती है।",
            "message": (
                "लगता है अभी आप बहुत कुछ मन में उठा रहे हैं। थोड़ा शांत करने वाला अभ्यास मदद कर सकता है। "
                "आप किसी भरोसेमंद व्यक्ति से भी बात कर सकते हैं। हालत भारी लगे तो Tele-MANAS 14416 पर मुफ्त बात करें।"
            ),
            "steps": [
                "कैल्म टूल्स में दो मिनट की धीमी साँस लें।",
                "आज किसी एक भरोसेमंद व्यक्ति को अपनी भावना बताएँ।",
                "भावना बहुत भारी हो जाए तो Tele-MANAS 14416 पर कॉल करें।",
            ],
            "trusted": "माता-पिता, वार्डन, टीचर या कॉलेज काउंसलर बिना जज किए सुन सकते हैं।",
            "helpline_note": "Tele-MANAS: मुफ्त, 24x7, कॉल करें 14416।",
        },
        "hinglish": {
            "title": "Share karne ke liye thanks. Yeh baat bhaari lagti hai.",
            "message": (
                "Lagta hai abhi aap bahut kuch mann mein utha rahe ho. Thoda calm karne wala exercise madad kar sakta hai. "
                "Aap kisi trusted insaan se bhi baat kar sakte ho. Agar feeling bhaari lage, Tele-MANAS 14416 par free baat karo."
            ),
            "steps": [
                "Calm tools mein do minute ki slow breathing karo.",
                "Aaj kisi ek trusted person ko apni feeling batao.",
                "Feeling bahut bhaari ho jaye toh Tele-MANAS 14416 par call karo.",
            ],
            "trusted": "Parent, warden, teacher ya college counsellor bina judge kiye sun sakte hain.",
            "helpline_note": "Tele-MANAS: free, 24x7, call 14416.",
        },
    }[key]
    return {"level": "DISTRESS", "helplines": HELPLINES, "emergency_number": "112", **copy}


def log_safety_event(db: Session, user_id: int, level: str, source: str) -> None:
    """Store only level, source and time. Never store the message text."""
    if level == "SAFE":
        return
    db.add(SafetyEvent(user_id=user_id, level=level, source=source))
    db.commit()


async def evaluate(
    db: Session,
    text: str,
    *,
    lang: str = "en",
    source: str = "check",
    user_id: int | None = None,
    llm: Any | None = None,
) -> dict[str, Any]:
    """Run keyword layer, then optional LLM layer, take the higher level, log non-SAFE events."""
    keyword_result = check(text, lang)
    level = keyword_result["level"]
    matched = keyword_result["matched"]

    if llm is not None and getattr(llm, "supports_safety", False):
        try:
            llm_result = await llm.classify_safety(text)
        except Exception:
            llm_result = "SAFE"
        if llm_result not in LEVEL_RANK:
            llm_result = "SAFE"
        if LEVEL_RANK[llm_result] > LEVEL_RANK[level]:
            level = llm_result
            matched = True

    if user_id is not None and level != "SAFE":
        log_safety_event(db, user_id, level, source)

    return {"level": level, "matched": matched, "payload": build_payload(level, lang)}
