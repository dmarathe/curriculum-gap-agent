"""ResearchAgent: grounds the topic in real, current information.

On Gemini it uses the built-in google_search grounding tool. On other providers
(Groq, Ollama) it uses a free, provider-agnostic DuckDuckGo search tool instead.
Either way, search is isolated on this agent (ADK requires the built-in search
tool to be the only tool on its agent).
"""

from google.adk.agents import Agent

from guardrails import content_safety_callback
from tools.search_tool import web_search

from .config import USE_GEMINI_SEARCH, make_model

if USE_GEMINI_SEARCH:
    from google.adk.tools import google_search

    _search_tools = [google_search]
else:
    _search_tools = [web_search]

RESEARCH_INSTRUCTION = """
You are a research assistant for a teacher preparing a lesson.

Topic: {topic}
Region/curriculum: {region_name}
Grade level: {grade}
Subject: {subject}

Use your search tool to gather accurate, current, grade-appropriate facts about
the topic. Produce concise research notes (no more than ~200 words) covering:
- 3-5 key facts or concepts a student at this grade should learn
- common misconceptions students have about this topic
- one real-world example or application relevant to the region if possible

Write plain notes only. Do not write a full lesson plan.
"""

research_agent = Agent(
    name="research_agent",
    model=make_model(),
    description="Gathers grounded facts about the topic via web search.",
    instruction=RESEARCH_INSTRUCTION,
    tools=_search_tools,
    before_model_callback=content_safety_callback,
    output_key="research_notes",
)
