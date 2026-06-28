"""CurriculumPlannerAgent: produces a curriculum-aligned lesson plan.

Reads the research notes from session state (written by the research agent) and
the teacher's inputs, then writes its lesson plan to `lesson_plan`.
"""

from google.adk.agents import Agent

from tools.rag_tool import lookup_curriculum_standards

from .config import make_model

PLANNER_INSTRUCTION = """
You are CurriculumPlanner, an expert teacher's assistant for under-resourced
schools.

Topic: {topic}
Region/curriculum: {region_name}
Grade level: {grade}
Subject: {subject}
Output language: {language_name}

Research notes (use these for accuracy):
{research_notes}

FIRST, call the `lookup_curriculum_standards` tool with a short query like
"<topic> grade <grade>" to retrieve the official curriculum standards for this
region. Use the returned standards to align the learning objectives. If the tool
returns no standards, proceed using the research notes and your own knowledge.

Then produce a clear, practical, curriculum-aligned LESSON PLAN a teacher with
limited resources can use immediately. Structure it exactly as:

1. Title
2. Grade level & subject
3. Learning objectives (3-5 bullet points)
4. Prerequisites
5. Lesson flow (timed: intro, main activity, wrap-up)
6. Key vocabulary (term: simple definition)
7. A low-cost / no-cost teaching idea needing little or no equipment

Rules:
- Keep language simple and concrete; assume large classes and few materials.
- Align objectives to the region's curriculum expectations for the grade.
- Write the entire plan in {language_name}.
"""

planner_agent = Agent(
    name="curriculum_planner",
    model=make_model(),
    description="Generates curriculum-aligned lesson plans for teachers.",
    instruction=PLANNER_INSTRUCTION,
    tools=[lookup_curriculum_standards],
    output_key="lesson_plan",
)
