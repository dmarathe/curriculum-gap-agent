"""Runs the multi-agent pipeline and returns the generated artifacts.

Seeds session state with the teacher's inputs so each sub-agent's instruction
can reference them via `{topic}`, `{grade}`, etc. After the SequentialAgent
finishes, the artifacts are read back from session state.
"""

import asyncio
import logging
import uuid

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from curriculum_agent.agent import root_agent
from curriculum_agent.config import APP_NAME, language_name, region_name

logger = logging.getLogger(__name__)

# Transient 503/429 blips are retried at the per-call HTTP layer (see
# Transient 503/500 blips are also retried at the per-call HTTP layer for Gemini
# (see config.make_model). Groq enforces a per-minute rate limit (429) that
# resets quickly, so a whole-pipeline retry with backoff recovers from it.
_MAX_ATTEMPTS = 3


def _transient_code(exc: BaseException) -> int | None:
    """Walk the exception cause chain looking for a 429/503 signal.

    Works across google-genai errors (ADK-wrapped) and LiteLLM errors (Groq),
    inspecting the `code`/`status_code` attributes, class name, and message text.
    """
    seen = 0
    cur: BaseException | None = exc
    while cur is not None and seen < 8:
        for attr in ("code", "status_code"):
            val = getattr(cur, attr, None)
            if val in (429, 503, 500):
                return 429 if val == 429 else 503
        name = type(cur).__name__.lower()
        if "ratelimit" in name:
            return 429
        text = str(cur)
        if "RESOURCE_EXHAUSTED" in text or "429" in text or "rate limit" in text.lower():
            return 429
        if "UNAVAILABLE" in text or "503" in text or "overloaded" in text.lower():
            return 503
        cur = cur.__cause__ or cur.__context__
        seen += 1
    return None

_ARTIFACT_KEYS = ("lesson_plan", "worksheet", "explainer", "research_notes")

_session_service = InMemorySessionService()
_runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=_session_service,
)


class ModelUnavailableError(RuntimeError):
    """Raised when the model is overloaded or out of quota."""


def _initial_state(
    topic: str,
    region: str | None,
    grade: str | None,
    subject: str | None,
    language: str,
) -> dict:
    return {
        "topic": topic,
        "region": region or "",
        "region_name": region_name(region),
        "grade": grade or "Not specified",
        "subject": subject or "Not specified",
        "language_name": language_name(language),
        # Pre-seed so instruction templating never fails if a stage is skipped.
        "research_notes": "",
        "lesson_plan": "",
        "worksheet": "",
        "explainer": "",
    }


async def generate_artifacts(
    topic: str,
    region: str | None = None,
    grade: str | None = None,
    subject: str | None = None,
    language: str = "en",
) -> dict:
    state = _initial_state(topic, region, grade, subject, language)

    last_error: Exception | None = None
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        try:
            return await _run_pipeline(state)
        except Exception as exc:  # noqa: BLE001 - we re-raise non-transient ones
            code = _transient_code(exc)
            if code is None:
                raise
            last_error = exc
            if attempt == _MAX_ATTEMPTS:
                break
            backoff = min(45, 15 * attempt)
            logger.warning(
                "Model transient %s; attempt %d/%d, retrying in %ds",
                code,
                attempt,
                _MAX_ATTEMPTS,
                backoff,
            )
            await asyncio.sleep(backoff)

    raise ModelUnavailableError(
        "The model is busy or rate-limited right now. Please wait a moment "
        "and try again."
    ) from last_error


async def _run_pipeline(state: dict) -> dict:
    user_id = "teacher"
    session_id = str(uuid.uuid4())
    await _session_service.create_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id, state=state
    )

    trigger = types.Content(
        role="user",
        parts=[types.Part(text="Generate the teaching materials for this topic.")],
    )

    async for _event in _runner.run_async(
        user_id=user_id, session_id=session_id, new_message=trigger
    ):
        pass

    session = await _session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    return {key: session.state.get(key, "") for key in _ARTIFACT_KEYS}
