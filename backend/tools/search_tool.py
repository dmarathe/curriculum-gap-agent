"""Provider-agnostic web search tool (free, no API key).

Uses DuckDuckGo via the `ddgs` package. Used by the research agent when the
model backend is not Gemini (the built-in google_search tool is Gemini-only).
"""

import logging

logger = logging.getLogger("curriculum_agent.tools")

_MAX_RESULTS = 5


def web_search(query: str) -> dict:
    """Search the web for current, factual information about a topic.

    Use this to gather accurate, grade-appropriate facts before writing.

    Args:
        query: What to search for, e.g. "photosynthesis facts for grade 7".

    Returns:
        A dict with a "results" list; each item has "title", "snippet", "url".
    """
    try:
        from ddgs import DDGS

        with DDGS() as ddgs:
            hits = ddgs.text(query, max_results=_MAX_RESULTS)
        results = [
            {
                "title": h.get("title", ""),
                "snippet": h.get("body", ""),
                "url": h.get("href", ""),
            }
            for h in (hits or [])
        ]
    except Exception as exc:  # pragma: no cover - network/dependency issues
        logger.warning("web_search failed: %s", exc)
        return {"results": [], "error": str(exc)}

    logger.info("web_search: query=%r -> %d results", query, len(results))
    return {"results": results}
