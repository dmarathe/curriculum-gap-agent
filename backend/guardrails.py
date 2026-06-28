"""Lightweight guardrails for input validation and content safety.

Two layers:
1. `validate_topic` - deterministic input checks at the API boundary (length,
   emptiness, obvious PII, clearly off-limits content). No model call.
2. `content_safety_callback` - an ADK before_model_callback that blocks a run
   if disallowed content reaches a model, demonstrating agent-level guardrails.
"""

import logging
import re

from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.genai import types

logger = logging.getLogger("curriculum_agent.guardrails")

MAX_TOPIC_LEN = 200

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE_RE = re.compile(r"\b(?:\+?\d[\s-]?){7,}\b")

# Minimal blocklist of clearly non-educational / unsafe content for a K-12 tool.
_BLOCKED_TERMS = {
    "porn",
    "pornographic",
    "explicit sex",
    "build a bomb",
    "make a bomb",
    "how to kill",
    "suicide methods",
}

_REFUSAL = (
    "I can only help create teaching materials for safe, school-appropriate "
    "topics. Please enter a valid classroom topic."
)


def validate_topic(topic: str) -> str | None:
    """Return an error message if the topic is invalid, else None."""
    text = (topic or "").strip()
    if not text:
        return "Please enter a topic."
    if len(text) > MAX_TOPIC_LEN:
        return f"Topic is too long (max {MAX_TOPIC_LEN} characters)."
    if not re.search(r"[A-Za-z\u00C0-\uFFFF]", text):
        return "Please enter a real topic (letters required)."
    if _EMAIL_RE.search(text) or _PHONE_RE.search(text):
        return "Please remove personal contact details from the topic."
    if _contains_blocked(text):
        return _REFUSAL
    return None


def _contains_blocked(text: str) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in _BLOCKED_TERMS)


def content_safety_callback(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> LlmResponse | None:
    """ADK before_model_callback: block disallowed content before a model call."""
    parts_text = []
    for content in llm_request.contents or []:
        for part in content.parts or []:
            if getattr(part, "text", None):
                parts_text.append(part.text)
    if _contains_blocked(" ".join(parts_text)):
        logger.warning("content_safety_callback blocked a request")
        return LlmResponse(
            content=types.Content(
                role="model", parts=[types.Part(text=_REFUSAL)]
            )
        )
    return None
