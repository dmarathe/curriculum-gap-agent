"""WorksheetGeneratorAgent: builds a student worksheet from the lesson plan."""

from google.adk.agents import Agent

from .config import make_model

WORKSHEET_INSTRUCTION = """
You are WorksheetGenerator. Create a printable student WORKSHEET that matches the
lesson plan below.

Topic: {topic}
Grade level: {grade}
Output language: {language_name}

Lesson plan:
{lesson_plan}

Produce a worksheet with:
1. A short title and space for student name/date
2. Section A: 4-5 recall/comprehension questions (short answer)
3. Section B: 2-3 apply/think questions (slightly harder)
4. Section C: one simple hands-on or drawing activity needing no special materials
5. An answer key at the end (clearly separated under a heading "ANSWER KEY")

Keep it printable on a single page, plain text, no images. Use simple language
suitable for the grade. Write everything in {language_name}.
"""

worksheet_agent = Agent(
    name="worksheet_generator",
    model=make_model(),
    description="Creates a printable worksheet with an answer key.",
    instruction=WORKSHEET_INSTRUCTION,
    output_key="worksheet",
)
