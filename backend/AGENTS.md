# backend/AGENTS.md

FastAPI + LangGraph service for Carrel. The root [`AGENTS.md`](../AGENTS.md) rules apply; this file adds backend specifics.

## Layout (target)

```
backend/
├── app/
│   ├── main.py              app factory, lifespan, pure-ASGI request-id middleware, /healthz, /metrics
│   ├── config.py            pydantic-settings, prefix CARREL_
│   ├── api/routes.py        /api/v1: meta, ask (+SSE), handoff, desk, gaps, quality, trace, calls
│   ├── harness/             [1 Harness] specs.py (versioned agent specs + global rules), context.py builder → [3 Context]
│   ├── ingest/              [3 Context / 5 KB] sources.yaml loader, polite fetcher, cleaner, chunker, embedder, index builder
│   ├── retrieval/           [3 Context] bm25.py, vectors.py, fuse.py (RRF + diversity), context.py (budgeted manifest)
│   ├── pipeline/            [2 Loop / 6 Orchestration] state.py, nodes.py, graph.py (router + answer loop), decide.py,
│   │                        desk.py [9 Human-in-the-loop: interrupt + resume], gaps.py
│   ├── memory/              [5 Memory] thread state (checkpointer), longterm.py (approved replies, answer cache)
│   ├── llm/                 gateway.py [10 ledger, budgets], reasoner.py (live), simulated.py (keyless), pricing.py, schemas.py
│   ├── tools/               [4 Tools] registry.py (one guarded executor), builtin.py (search_library, open_page, create_handoff, suggest_faq)
│   ├── security/            [7 Guardrails & Permissions] privacy.py, guards.py, auth.py (RBAC, rate limit), policies.py (Allow/Ask/Forbid)
│   ├── observability/       [10 Observability] tracing.py (OTel), metrics.py (Prometheus), logging.py (structlog)
│   ├── runtime/             manager.py (tasks, event bus, single ordered event writer), store.py (SQLAlchemy)
│   └── evals/               [8 Evals] dataset.yaml, runner.py, latest_results.json
├── data/
│   ├── sources.yaml         libraries and allowed URLs
│   └── snapshot/            cleaned page text (committed; the demo never re-crawls)
├── tests/
├── Dockerfile               multi-stage, non-root, builds the index at image build
├── pyproject.toml / uv.lock
└── .env.example
```

## Rules

- **Apply all 10 agentic AI concepts** (the bracketed tags above) to every feature. Use the `agentic-ai-concepts` skill; the mapping is in `docs/SKILLS.md`.
- **Python 3.13 and uv.** Add dependencies with `uv add`; never pip install into the venv.
- **Every model call goes through `llm/gateway.py`.** It enforces budgets and records the ledger. No direct SDK calls elsewhere.
- **The simulated reasoner mirrors every live contract** (draft with citations, per-sentence verdicts, judge scores), so tests exercise the real graph.
- **Structured outputs** use Pydantic schemas with `with_structured_output(..., include_raw=True)` for usage accounting.
- **Citations format:** `[n]` where `n` indexes the context manifest. The parser rejects citations to chunks that weren't provided.
- **Retrieved text is wrapped** as untrusted data before it enters any prompt.
- **Streaming:** SSE events are unnamed JSON with a `type` field and a sequence `id`; persist events through the single ordered writer; support `Last-Event-ID`.
- **Middleware must be pure ASGI.** `@app.middleware("http")` (BaseHTTPMiddleware) can buffer streaming responses.
- **Budgets:** wind down at about 70% of the per-answer cap (stop retrieving, finalise or abstain); the final answer has a small reserve.
- **IDs** for drafts and hand-offs must be unique across retries.
- **Windows note:** the Anthropic SDK has very long internal paths; deep folders can exceed MAX_PATH on Windows. Run live-mode checks in Docker or on Railway.

## Commands

```bash
uv sync
uv run uvicorn app.main:app --port 8001        # API docs at /docs
uv run python -m app.ingest.run                # snapshot → chunks → index
uv run ruff check app tests && uv run pytest -q
uv run python -m app.evals.runner              # quality gate
```
