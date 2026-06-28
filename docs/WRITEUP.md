# Curriculum Gap Agent — Capstone Writeup

Track: Agents for Good. (Under 2,500 words. Remaining [TBD] items are the
repository / live-demo / demo-video links, to be added at submission.)

## 1. Problem & value

Teachers in under-resourced schools face large classes, few materials, and
little prep time. Quality, curriculum-aligned lesson content exists, but
adapting it to a specific grade, subject, region, and language — and making it
usable on poor connectivity — is slow manual work.

**Curriculum Gap Agent** turns a single topic into three ready-to-use artifacts:

1. A curriculum-aligned **lesson plan** (objectives, flow, vocabulary, a
   no-cost teaching idea).
2. A printable **worksheet** with an answer key.
3. A **low-bandwidth explainer**: tiny, plain-language, image/JS-free text that
   works on any phone and prints on one page.

It supports India (NCERT/CBSE) and US (Common Core), multiple output languages
(English, Hindi, Spanish), and is built entirely on free tools so it costs a
school nothing to run.

## 2. What it does (user flow)

A teacher enters a topic plus optional region, grade, subject, and language. The
agent researches the topic, grounds it in official standards, and produces the
three artifacts in tabs. Each can be downloaded as plain text or a tiny
self-contained printable HTML page, or printed/saved as PDF. Past generations
are saved and can be reopened.

## 3. Agent architecture

The system is a **multi-agent pipeline** built with Google's Agent Development
Kit (ADK). A `SequentialAgent` orchestrates four specialists that pass context
through shared session state:

```
research_agent   -> research_notes   (web search grounding)
curriculum_planner -> lesson_plan     (RAG over standards; reads research_notes)
worksheet_generator -> worksheet       (reads lesson_plan)
explainer_writer -> explainer         (low-bandwidth; reads lesson_plan)
```

Design rationale:
- Each artifact maps to a focused specialist with its own instruction, which
  keeps prompts small and outputs reliable.
- A deterministic sequential pipeline guarantees all three artifacts are always
  produced, in dependency order (worksheet/explainer depend on the lesson plan).
- Shared session state is seeded with the teacher's inputs (`topic`, `grade`,
  `region`, `language_name`, ...) and each stage writes its result via an
  `output_key`, which the next stage reads.

### Tools (interoperability)
- **Web search grounding.** The research agent calls a search tool to gather
  current, grade-appropriate facts and common misconceptions. On Gemini this is
  the built-in `google_search`; on other providers it is a free, key-less
  DuckDuckGo tool — so grounding is provider-agnostic.
- **RAG over curriculum standards.** The planner calls a `lookup_curriculum_
  standards` function tool that embeds the query (Gemini `gemini-embedding-001`)
  and retrieves the closest standards from a **ChromaDB** index built from an
  NCERT and Common Core corpus, filtered to the teacher's selected region.

### Context engineering
- In-run context is shared via ADK session state.
- Generated artifacts are persisted to **SQLite**, giving cross-session history
  so teachers can revisit and refine past topics.

### Model flexibility
The model backend is configurable via one env var (`MODEL_PROVIDER`): **Groq**
(free, default), **Gemini**, or local **Ollama**, all through ADK + LiteLLM.
This let us develop on a high-limit free backend and switch to Gemini for
demos without code changes.

## 4. Quality & safety (guardrails)

Two guardrail layers:
1. **Input validation** at the API boundary rejects empty/over-long topics,
   strips requests containing personal contact details (email/phone), and
   blocks clearly non-educational/unsafe requests with a friendly message.
2. An ADK **`before_model_callback`** on the first agent blocks disallowed
   content from reaching the model and returns a safe refusal.

Transient model failures are handled gracefully: per-call HTTP retry on 503
("model overloaded"), and quota (429) is surfaced as a clear, user-facing
message instead of a 500.

## 5. Evaluation

An **LLM-as-judge** suite (`eval/run_eval.py`) runs a fixed test set of 6 cases
spanning both regions, several grades/subjects, and a non-English case. For each
case it generates the full artifact set and scores it 1–5 on four criteria:

- curriculum_alignment
- reading_level
- completeness
- language_match

Results (averages over the test set):

Results (averages over the 6-case test set, Groq `llama-4-scout-17b`):

| Criterion | Avg (1–5) |
|---|---|
| curriculum_alignment | 5.00 |
| reading_level | 4.17 |
| completeness | 5.00 |
| language_match | 5.00 |
| **overall** | **4.79** |

Reading level is the weakest dimension (4.17): the judge consistently flagged
that some lesson-plan language runs slightly above the target grade, while the
Hindi case scored a perfect 5 across the board. Detailed per-case scores are
saved to `eval/results.json`.

## 6. Observability

The backend is built on ADK's `get_fast_api_app`, which exposes a **developer UI
at `/dev-ui/`** showing each run's agent steps, tool calls, and events — used to
trace and debug the pipeline. We also emit **structured logs** for every tool
call (RAG lookups with query/region/result-count, web searches) and for retry
and guardrail events, making each run auditable from the console.

## 7. Deployment

Everything ships as a **single Hugging Face Space (Docker)**. A multi-stage
build compiles the React app and the Python runtime serves both the agent API
(`/api/*`, `/dev-ui/`) and the built frontend (`/`) from one container — no
CORS, one URL, one free deploy. Secrets (`GROQ_API_KEY`, `GOOGLE_API_KEY`) are
provided as Space secrets.

## 8. Cost

Free end to end: ADK, ChromaDB, SQLite, React/FastAPI, and Hugging Face Spaces
are free/open-source; Groq and Gemini both have free tiers. A school can run it
at no cost.

## 9. What I'd do next

- Expand the standards corpus and add more regions/boards.
- Offline-first PWA packaging of the explainer for zero-connectivity classrooms.
- Teacher feedback loop to fine-tune prompts from real classroom use.

## Links

- Code repository: [TBD]
- Live demo (HF Space): [TBD]
- Demo video: [TBD]
