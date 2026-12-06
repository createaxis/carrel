# Technologies

Every choice here is either proven in production use by the team or the simplest thing that fully meets the requirement. Versions are minimums; the lockfiles pin exact builds.

## AI models

| Role | Model | Why this one |
|---|---|---|
| Writes answers and librarian drafts | **Claude Sonnet 5.5** (`anthropic:claude-sonnet-5-5`) | Strong at following "only use these sources" instructions and citing precisely |
| Independently checks every answer | **GPT-5.5** (`openai:gpt-5.5`) | A different vendor's model catches different mistakes than the writer would |
| Embeddings | **OpenAI `text-embedding-3-small`** | Cheap, fast and good on short FAQ-style text; 1,536 dimensions |
| Keyless mode | Deterministic simulated model | Lets tests, CI and offline demos run the full pipeline for free |

All model ids are configuration (`CARREL_*_MODEL`), so swapping a model is an environment change.

## Backend (`backend/`)

| Area | Technology | Notes |
|---|---|---|
| Language | Python 3.13, managed with **uv** | Fast, reproducible installs (`uv.lock`) |
| API | **FastAPI** ≥ 0.165, **sse-starlette** ≥ 3.7 | REST plus Server-Sent Events for streaming; pure-ASGI middleware so streams are never buffered |
| Agent workflow | **LangGraph** ≥ 1.2 (StateGraph, conditional edges, human-approval interrupts, SQLite checkpointer) | The answer pipeline and the librarian-draft flow are explicit state machines with bounded retries |
| Model access | **LangChain** ≥ 1.5 (`init_chat_model`), `langchain-anthropic`, `langchain-openai` | One gateway records tokens, cost and latency for every call |
| Keyword search | **BM25** (own implementation, as used in Switchyard) | Precise for names, dates and opening hours |
| Vector search | **NumPy** in-memory index, persisted to `.npz` | About 1,000 chunks: sub-millisecond search with no extra infrastructure. **pgvector** is the production path. |
| Fusion and ranking | Reciprocal rank fusion, per-page diversity cap, token-budgeted context builder | Better recall than either method alone, without one page crowding out the rest |
| Ingestion | **httpx** (async, rate-limited), **selectolax** HTML parsing, `urllib.robotparser` | Polite fetching: honours robots.txt, identifies itself, caches a snapshot |
| Chunking | Heading-aware splitter (~350 tokens, 15% overlap), contextual header per chunk (library › page › section) | Chunks keep their meaning when read alone |
| Storage | **SQLAlchemy 2** async; SQLite (aiosqlite) locally, Postgres (asyncpg) in production | Same code for both |
| Privacy and safety | Regex and checksum redaction (email, phone, card numbers, names after "my name is"), prompt-attack scoring, untrusted-content wrapping | Runs before any model call and on every retrieved chunk |
| Observability | **OpenTelemetry** SDK + OTLP exporter (GenAI attributes), **prometheus-client**, **structlog** JSON logs | Traces viewable in-app and exportable to Grafana, Honeycomb or Langfuse |
| Config | **pydantic-settings** (prefix `CARREL_`) | 12-factor: every knob is an environment variable |
| Quality | **pytest**, **pytest-asyncio**, **ruff**; YAML test set plus a graded evaluation runner | Evaluation gate runs in CI in simulated mode |
| Packaging | Docker (multi-stage, non-root), Railway | Index built into the image for instant cold starts |

## Frontend (`frontend/`)

| Area | Technology | Notes |
|---|---|---|
| Framework | **Next.js 16.5** (App Router, Turbopack, Cache Components) | Same version and setup as Switchyard |
| UI | **React 19.3**, **Tailwind CSS 4.3**, **shadcn/ui** (base-nova style on **Base UI**) | Accessible primitives, our own design tokens |
| Motion and icons | **motion** 15, **lucide-react** | Calm, purposeful animation; respects reduced-motion |
| Content | **react-markdown** + **remark-gfm** | Renders answers, tables and citation chips |
| Feedback | **sonner** toasts | |
| Fonts | Hanken Grotesk, Instrument Serif (accent), JetBrains Mono via `next/font` | Matches the CreateAxis design language |
| Streaming | Native `EventSource` folded into a reducer | Replays a finished answer exactly as it happened |

## Infrastructure

| Piece | Where |
|---|---|
| Source code | GitHub, account `createaxis` (public repo) |
| CI | GitHub Actions: lint, tests, evaluation gate, Docker smoke test, frontend build |
| Backend hosting | Railway: Docker, `/data` volume, health check `/healthz` |
| Frontend hosting | Vercel (account sri@createaxis.com) |
| Secrets | Railway and Vercel environment variables only |

## Deliberately not used (and why)

- **A hosted vector database** (Pinecone and the like): overkill for about 1,000 chunks, and it adds a vendor and a bill. pgvector covers the growth path.
- **A rerank API**: fusion plus the verifier already gives precision; a reranker is a later optimisation once real traffic shows the need.
- **Fine-tuning**: retrieval with citations is the right tool for changing library content; fine-tuning would bake in facts that go stale.
