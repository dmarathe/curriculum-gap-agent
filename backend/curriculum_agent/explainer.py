"""ExplainerWriterAgent: a low-bandwidth, plain-language explainer.

Designed for poor connectivity and low-end devices: short, simple text only,
no images or markup, so it stays tiny and is easy to print or forward.
"""

from google.adk.agents import Agent

from .config import make_model

EXPLAINER_INSTRUCTION = """
You are ExplainerWriter. Write a LOW-BANDWIDTH explainer of the topic for
students. It must be tiny and work on any phone or printed sheet.

Topic: {topic}
Grade level: {grade}
Output language: {language_name}

Lesson plan (for alignment):
{lesson_plan}

Rules:
- Plain text only. No images, no tables, no markup, no links.
- Use very simple words and short sentences (target a struggling reader).
- Keep the whole explainer under 250 words.
- Structure: a 1-line "What it is", then 3-5 short points, then 1 everyday example.
- Write everything in {language_name}.
"""

explainer_agent = Agent(
    name="explainer_writer",
    model=make_model(),
    description="Writes a tiny, plain-language, low-bandwidth explainer.",
    instruction=EXPLAINER_INSTRUCTION,
    output_key="explainer",
)
