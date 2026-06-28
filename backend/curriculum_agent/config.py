"""Shared configuration for the Curriculum Gap Agent.

The model backend is provider-configurable via env so we can develop on a free,
high-limit backend (Groq or local Ollama) and switch to Gemini for the final
demo without code changes:

    MODEL_PROVIDER=groq    (default) -> Groq free cloud via LiteLLM
    MODEL_PROVIDER=gemini            -> Gemini (Google AI Studio free tier)
    MODEL_PROVIDER=ollama            -> local Ollama via LiteLLM
"""

import os

from google.adk.models import Gemini
from google.adk.models.lite_llm import LiteLlm
from google.genai.types import HttpRetryOptions

MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "groq").lower()

# Per-provider model ids (overridable via env).
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
GROQ_MODEL = os.getenv("GROQ_MODEL", "groq/meta-llama/llama-4-scout-17b-16e-instruct")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "ollama_chat/llama3.1")

# Gemini intermittently returns 503 ("high demand"). Retrying the individual
# model call rides out these blips without redoing successful pipeline work. We
# deliberately do NOT retry 429 (quota): on a low daily cap, retrying just burns
# more budget; we surface a clear message instead (see generate.py).
_GEMINI_RETRY = HttpRetryOptions(
    attempts=4,
    initialDelay=2.0,
    maxDelay=20.0,
    expBase=2.0,
    jitter=0.5,
    httpStatusCodes=[500, 503],
)


def make_model():
    """Build a model instance for the configured provider (one per agent)."""
    if MODEL_PROVIDER == "gemini":
        return Gemini(model=GEMINI_MODEL, retry_options=_GEMINI_RETRY)
    if MODEL_PROVIDER == "ollama":
        return LiteLlm(model=OLLAMA_MODEL)
    # default: groq
    return LiteLlm(model=GROQ_MODEL)


# True when the built-in (Gemini-only) google_search tool is usable. For other
# providers we fall back to a provider-agnostic DuckDuckGo search tool.
USE_GEMINI_SEARCH = MODEL_PROVIDER == "gemini"

APP_NAME = "curriculum_agent"

SUPPORTED_REGIONS = {
    "ncert": "India (NCERT/CBSE)",
    "common_core": "United States (Common Core)",
}

SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "es": "Spanish",
}


def region_name(region: str | None) -> str:
    if not region:
        return "Not specified"
    return SUPPORTED_REGIONS.get(region, region)


def language_name(language: str | None) -> str:
    if not language:
        return "English"
    return SUPPORTED_LANGUAGES.get(language, language)
