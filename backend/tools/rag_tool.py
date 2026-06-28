"""RAG tool: retrieves relevant curriculum standards for the planner agent.

Exposed to the CurriculumPlannerAgent as a function tool. The agent passes a
query (usually the topic + grade); the tool reads the teacher's selected region
from session state and returns the closest matching standards from ChromaDB.
"""

import logging

from google.adk.tools import ToolContext

from rag.embeddings import embed_query
from rag.store import get_collection

logger = logging.getLogger("curriculum_agent.tools")

_TOP_K = 4


def lookup_curriculum_standards(query: str, tool_context: ToolContext) -> dict:
    """Look up official curriculum standards relevant to a topic.

    Use this to ground the lesson plan in real standards before writing it.

    Args:
        query: A short description of the topic and grade, e.g.
            "fractions grade 4" or "photosynthesis grade 7".

    Returns:
        A dict with a "standards" list. Each item has the standard "text" and
        its "region". Returns an empty list if nothing relevant is found.
    """
    region = (tool_context.state.get("region") or "").strip()

    where = {"region": region} if region and region != "unknown" else None

    try:
        collection = get_collection()
        results = collection.query(
            query_embeddings=[embed_query(query)],
            n_results=_TOP_K,
            where=where,
        )
    except Exception as exc:  # pragma: no cover - defensive
        return {"standards": [], "error": str(exc)}

    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    standards = [
        {"text": doc, "region": (meta or {}).get("region", "")}
        for doc, meta in zip(docs, metas)
    ]
    logger.info(
        "RAG lookup: query=%r region=%r -> %d standards",
        query,
        region or "(any)",
        len(standards),
    )
    return {"standards": standards}
