"""LLM-as-judge: scores a generated artifact set against a rubric.

Uses the same configured model provider as the agents. The judge returns scores
1-5 on four criteria plus a one-line justification, as JSON.
"""

import json
import re
import uuid

from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from curriculum_agent.config import language_name, make_model, region_name

JUDGE_INSTRUCTION = """
You are a strict evaluator of AI-generated teaching materials. You are given a
request and the generated lesson plan, worksheet, and low-bandwidth explainer.

Score each criterion from 1 (poor) to 5 (excellent):
- curriculum_alignment: objectives fit the stated region/grade/subject.
- reading_level: language suits the grade and low-resource learners.
- completeness: lesson plan, worksheet (with answer key), and explainer are all
  present and usable.
- language_match: the materials are written in the requested output language.

Respond with ONLY a JSON object, no prose, in exactly this shape:
{"curriculum_alignment": <int>, "reading_level": <int>, "completeness": <int>,
 "language_match": <int>, "justification": "<one short sentence>"}
"""

_CRITERIA = ["curriculum_alignment", "reading_level", "completeness", "language_match"]

_judge_agent = Agent(
    name="rubric_judge",
    model=make_model(),
    description="Scores generated teaching materials against a rubric.",
    instruction=JUDGE_INSTRUCTION,
)

_session_service = InMemorySessionService()
_runner = Runner(
    agent=_judge_agent,
    app_name="curriculum_judge",
    session_service=_session_service,
)


def _build_eval_prompt(case: dict, artifacts: dict) -> str:
    return (
        f"REQUEST\n"
        f"Topic: {case.get('topic')}\n"
        f"Region: {region_name(case.get('region'))}\n"
        f"Grade: {case.get('grade')}\n"
        f"Subject: {case.get('subject')}\n"
        f"Output language: {language_name(case.get('language', 'en'))}\n\n"
        f"LESSON PLAN\n{artifacts.get('lesson_plan', '')}\n\n"
        f"WORKSHEET\n{artifacts.get('worksheet', '')}\n\n"
        f"EXPLAINER\n{artifacts.get('explainer', '')}\n"
    )


def _parse_scores(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return {"error": "no JSON in judge output", "raw": text[:200]}
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        return {"error": f"bad JSON: {exc}", "raw": text[:200]}
    for c in _CRITERIA:
        try:
            data[c] = int(data.get(c, 0))
        except (TypeError, ValueError):
            data[c] = 0
    return data


async def judge_artifacts(case: dict, artifacts: dict) -> dict:
    user_id = "judge"
    session_id = str(uuid.uuid4())
    await _session_service.create_session(
        app_name="curriculum_judge", user_id=user_id, session_id=session_id
    )
    message = types.Content(
        role="user",
        parts=[types.Part(text=_build_eval_prompt(case, artifacts))],
    )
    final_text = ""
    async for event in _runner.run_async(
        user_id=user_id, session_id=session_id, new_message=message
    ):
        if event.is_final_response() and event.content and event.content.parts:
            final_text = "".join(p.text for p in event.content.parts if p.text)
    return _parse_scores(final_text)
