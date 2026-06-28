"""Root orchestrator for the Curriculum Gap Agent.

A SequentialAgent runs the specialists in order, passing context through session
state:

    research_agent  -> research_notes
    planner_agent   -> lesson_plan   (reads research_notes)
    worksheet_agent -> worksheet     (reads lesson_plan)
    explainer_agent -> explainer     (reads lesson_plan)

This deterministic pipeline always produces all three teacher-facing artifacts
(lesson plan, worksheet, low-bandwidth explainer) for a given topic.
"""

from google.adk.agents import SequentialAgent

from .explainer import explainer_agent
from .planner import planner_agent
from .research import research_agent
from .worksheet import worksheet_agent

root_agent = SequentialAgent(
    name="curriculum_gap_pipeline",
    description=(
        "Turns a teacher's topic into a curriculum-aligned lesson plan, "
        "worksheet, and low-bandwidth explainer."
    ),
    sub_agents=[
        research_agent,
        planner_agent,
        worksheet_agent,
        explainer_agent,
    ],
)
