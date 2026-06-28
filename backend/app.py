"""FastAPI entrypoint for the Curriculum Gap Agent.

Built on ADK's `get_fast_api_app`, which gives us:
  - the ADK dev UI at `/dev-ui/` (observability: traces, sessions, events)
  - standard agent run endpoints

On top of that we add a clean `/api/generate` route for the React frontend,
and (in later phases) serve the built React app as static files.
"""

import asyncio  # noqa: E402
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")

from fastapi import HTTPException  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from google.adk.cli.fast_api import get_fast_api_app  # noqa: E402
from pydantic import BaseModel  # noqa: E402

import db  # noqa: E402
from generate import ModelUnavailableError, generate_artifacts  # noqa: E402
from guardrails import validate_topic  # noqa: E402

db.init_db()

# Best-effort: build the RAG index on first startup if it is empty (e.g. in a
# fresh container). Requires GOOGLE_API_KEY for embeddings; if unavailable, the
# RAG tool degrades gracefully to no standards.
try:
    from rag.store import get_collection  # noqa: E402

    if get_collection().count() == 0:
        from rag.ingest import build_index  # noqa: E402

        build_index()
except Exception as _exc:  # noqa: BLE001
    logging.getLogger("app").warning("RAG index init skipped: %s", _exc)

# agents_dir is the directory that contains the `curriculum_agent` package.
app = get_fast_api_app(
    agents_dir=str(BACKEND_DIR),
    web=True,
    allow_origins=["*"],
)


class GenerateRequest(BaseModel):
    topic: str
    region: str | None = None
    grade: str | None = None
    subject: str | None = None
    language: str = "en"


class GenerateResponse(BaseModel):
    lesson_plan: str
    worksheet: str
    explainer: str
    research_notes: str


@app.post("/api/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest) -> GenerateResponse:
    topic_error = validate_topic(req.topic)
    if topic_error:
        raise HTTPException(status_code=400, detail=topic_error)
    try:
        artifacts = await generate_artifacts(
            topic=req.topic.strip(),
            region=req.region,
            grade=req.grade,
            subject=req.subject,
            language=req.language,
        )
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    await asyncio.to_thread(
        db.save_generation,
        req.topic.strip(),
        req.region,
        req.grade,
        req.subject,
        req.language,
        artifacts,
    )
    return GenerateResponse(**artifacts)


@app.get("/api/history")
async def history() -> list[dict]:
    return await asyncio.to_thread(db.list_generations)


@app.get("/api/history/{gen_id}")
async def history_item(gen_id: str) -> dict:
    record = await asyncio.to_thread(db.get_generation, gen_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Not found.")
    return record


# Serve the built React app if present (Phase 7). Mounted last so it does not
# shadow the API/dev-ui routes registered above.
_frontend_dist = BACKEND_DIR.parent / "frontend" / "dist"
if _frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_frontend_dist), html=True), name="ui")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
    )
