# Curriculum Gap Agent

A free, local-first multi-agent web app for under-resourced schools. A teacher
enters a topic (plus optional region, grade, subject, and language) and the
agent produces a curriculum-aligned **lesson plan**, a **worksheet**, and a
**low-bandwidth explainer**.

Built for the Google x Kaggle *5-Day AI Agents: Intensive Vibe Coding* capstone
("Agents for Good" track).

## Demo

![Curriculum Gap Agent demo](demo/curriculum_gap_agent.gif)

## Tech stack

- **Agent framework:** Google ADK (`google-adk`), multi-agent `SequentialAgent` pipeline
- **Models (provider-configurable via `MODEL_PROVIDER`):** Groq (default, free), Gemini, or local Ollama — through ADK + LiteLLM
- **Tools:** web search grounding (DuckDuckGo, or Gemini `google_search`) + RAG over curriculum standards
- **Backend:** FastAPI (via ADK `get_fast_api_app`) — includes the ADK dev UI for observability
- **Frontend:** React + Vite (tabs, history, download/print, multilingual)
- **RAG:** ChromaDB + Gemini embeddings (`gemini-embedding-001`) over NCERT + Common Core standards
- **Persistence:** SQLite (history of past generations)
- **Hosting:** a single Hugging Face Space (Docker) serving the API and the built React app

All tools are free / open-source, and the Gemini API has a free tier.

## Project layout

```
backend/
  curriculum_agent/    # ADK agent package (root_agent lives here)
  app.py               # FastAPI app: ADK dev UI + /api/generate + serves frontend/dist
  generate.py          # Runs the agent via ADK Runner, returns final text
  requirements.txt
  .env.example
frontend/              # React + Vite UI (built to frontend/dist)
```

## Local setup

### 1. Get free API keys

```bash
cp backend/.env.example backend/.env
```

Then edit `backend/.env`:
- `GROQ_API_KEY` — free at https://console.groq.com/keys (default model provider)
- `GOOGLE_API_KEY` — free at https://aistudio.google.com/apikey (used for RAG
  embeddings; also usable as a model provider via `MODEL_PROVIDER=gemini`)

### 2. Backend

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt

# Build the curriculum RAG index (one time; re-run if the corpus changes)
cd backend && ../.venv/bin/python -m rag.ingest

# Start the API + dev UI
../.venv/bin/python app.py
# API + dev UI on http://127.0.0.1:8000  (dev UI at /dev-ui/)
```

### 3. Frontend (dev)

```bash
cd frontend
npm install
npm run dev
# UI on http://127.0.0.1:5173 (proxies /api to the backend)
```

## Evaluation

An LLM-as-judge eval suite scores generated materials (curriculum alignment,
reading level, completeness, language match) over a fixed test set:

```bash
cd backend && ../.venv/bin/python -m eval.run_eval
# prints a score table and writes eval/results.json
```

## Deploy (single Hugging Face Space, Docker)

One container builds the React app and serves it together with the agent API.

1. Create a new Space -> SDK: **Docker**.
2. Push this repo to the Space. Add a `README.md` front matter on the Space:

```yaml
---
title: Curriculum Gap Agent
sdk: docker
app_port: 7860
---
```

3. In the Space **Settings -> Secrets**, add `GROQ_API_KEY` (and `GOOGLE_API_KEY`
   for RAG embeddings). Optionally set `MODEL_PROVIDER` (default `groq`).
4. The container listens on `$PORT` (7860) and serves the UI at `/` and the API
   at `/api/*`.

Build/run locally with Docker:

```bash
docker build -t curriculum-gap-agent .
docker run -p 7860:7860 --env-file backend/.env curriculum-gap-agent
# open http://localhost:7860
```

## Build status

- [x] Phase 0 — scaffold + dependencies
- [x] Phase 1 — single planner agent vertical slice
- [x] Phase 2 — multi-agent (research + planner + worksheet + explainer)
- [x] Phase 3 — RAG grounding (ChromaDB + Gemini embeddings)
- [x] Phase 4 — session state + SQLite persistence + history UI
- [x] Phase 5 — guardrails, multilingual, low-bandwidth export
- [x] Phase 6 — evaluation (LLM-as-judge) + structured logging
- [x] Phase 7 — single-Space Docker deploy (Dockerfile + static serving)
- [ ] Phase 8 — writeup + demo video
