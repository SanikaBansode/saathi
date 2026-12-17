"""Optional emotion hint for journal entries.

Off by default (`ENABLE_EMOTION_MODEL=false`). When enabled, it lazily loads a
Hugging Face text-classification pipeline. Any failure returns None so journal
saving never depends on the optional model.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from app.config import get_settings

logger = logging.getLogger("mindcare.emotion")


@lru_cache(maxsize=1)
def _pipeline() -> Any | None:
    settings = get_settings()
    if not settings.enable_emotion_model:
        return None
    try:
        from transformers import pipeline  # type: ignore[import-not-found]

        pipe = pipeline("text-classification", model=settings.hf_emotion_model, top_k=1)
        logger.info("Loaded emotion model %s", settings.hf_emotion_model)
        return pipe
    except Exception as exc:  # pragma: no cover - optional dependency
        logger.warning("Emotion model is not available: %s", exc)
        return None


def emotion_hint(text: str) -> str | None:
    """Return a simple emotion label for the text, or None when disabled/unavailable."""
    pipe = _pipeline()
    if pipe is None:
        return None
    try:
        result = pipe(text[:512])
        if isinstance(result, list) and result:
            top = result[0]
            if isinstance(top, list) and top:
                top = top[0]
            if isinstance(top, dict):
                return str(top.get("label", "")).lower() or None
    except Exception as exc:  # pragma: no cover - optional dependency
        logger.warning("Emotion hint failed: %s", exc)
    return None
