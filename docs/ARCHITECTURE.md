# Architecture

> **Concept map:** this design implements all 10 agentic AI concepts (Harness, Loop, Context, Tools, Memory, Orchestration, Guardrails & Permissions, Evals, Human-in-the-Loop, Observability). Each component below is tagged; the full mapping with code locations is in [`SKILLS.md`](SKILLS.md).

## System overview

```
                 ┌──────────────────────────── frontend (Next.js, Vercel) ────────────────────────────┐
                 │  Ask the Library   ·   Librarian desk   ·   Quality   ·   Under the hood            │
                 └───────────────┬───────────────────────────────────────────────▲────────────────────┘
                     REST + SSE  │                                               │ streamed tokens, steps
                 ┌───────────────▼──────────────── backend (FastAPI, Railway) ────┴────────────────────┐
                 │                                                                                     │
  question ──▶   │  privacy filter ─▶ router ─▶ retrieve ─▶ draft ─▶ verify ─┬─▶ answer (stream)        │
                 │      (redact)     (answer/   (hybrid    (Claude)  (GPT,   │                          │
                 │                    hand-off)  search)              other  └─▶ retry once with a      │
                 │                                                    vendor)     rewritten query, or   │
                 │                                                                abstain + hand-off    │
                 │                                                                                     │
                 │  ledger (tokens, cost) · traces (OpenTelemetry) · budgets · event log (replayable)  │
                 └──────────────┬──────────────────────────────┬───────────────────────────────────────┘
                                │                              │
                     index (chunks + vectors)          SQLite / Postgres
                     built from the page snapshot      questions, drafts, hand-offs, events
```

## The answer pipeline (a LangGraph state machine)

| Step | What happens | Why |
|---|---|---|
| **1. Privacy filter** [7] | Redact names, emails, phones and library card numbers from the question. Block obvious prompt attacks before any model call. | Patron privacy; attacks cost nothing to stop |
| **2. Router** [6] | Classify: answerable from pages, needs a person (account-specific, e.g. "my fines"), or out of scope. | Account questions go straight to a hand-off; never guess about a person's record |
| **3. Retrieve** [3, 4, 5] | Hybrid search over the chosen library's chunks: BM25 + vector similarity, fused with reciprocal rank fusion, then a diversity cap (at most 2 chunks per page). | Keyword precision for "Sunday hours"; meaning for "can I take a laptop home" |
| **4. Assemble context** [3] | Rank and fit chunks into a token budget. Each chunk carries a header: library › page › section, plus its URL. Record a manifest of what was included and why. | The model sees less, but the right things; the manifest is shown in "Under the hood" |
| **5. Draft** [1] | Claude Sonnet 5.5 writes a short answer. Every factual sentence ends with `[n]` citations to the provided chunks. If the context doesn't contain the answer, it must say so. | Grounded, cited output |
| **6. Verify** [7, 8] | GPT-5.5 (a different vendor) checks each sentence: is it supported by the cited chunk? It returns `supported` / `partly` / `unsupported`, per sentence, with a note. | An independent second opinion catches what the writer misses |
| **7. Decide** [2] | All supported → stream the final answer. Unsupported sentences → retry once with a rewritten query and wider retrieval. Still unsupported or weak retrieval → abstain and offer a hand-off. | Bounded loop: at most 2 attempts, then honesty |
| **8. Record** [10] | Write events, ledger entries and the confidence level. Unanswered questions feed the content-gap list. | Everything is replayable and measurable |

The final answer streams over Server-Sent Events: step events first ("searching", "checking"), then tokens, then citations and confidence.

### Librarian desk flow [9 Human-in-the-Loop]

`question (or hand-off) → retrieve → draft reply with sources → verify → staged draft`. A librarian approves, edits or discards. Approval marks the draft "sent" inside Carrel only. The graph pauses with a human-approval interrupt and resumes from a durable checkpoint, so a pending draft survives restarts.

### Content gaps [2 Loop: learn, 6 Orchestration]

Abstained and low-confidence questions are clustered by topic (embedding similarity). For each cluster, Claude drafts a suggested FAQ entry, marked as a suggestion, for a librarian to verify and publish in their own system.

## Data model (SQLite locally, Postgres in production)

| Table | Holds |
|---|---|
| `libraries` | id, name, homepage, licence/attribution note |
| `pages` | id, library, url, title, fetched_at, content hash |
| `chunks` | id, page, section path, text, tokens, embedding (vector) |
| `questions` | id, library, redacted text, channel (patron/desk), created_at |
| `answers` | question, text, citations, confidence, verdicts, cost, latency, status |
| `drafts` | question, reply text, sources, status (staged/approved/discarded), approved_by |
| `events` | per-question ordered event log for replay |

For the POC the vector index is held in memory and persisted as a NumPy file. Moving to pgvector is a schema change, not a redesign.

## API (all under `/api/v1`)

| Route | Purpose |
|---|---|
| `GET /meta` | mode (live or simulated), models, libraries, example questions, budgets |
| `POST /ask` | start an answer; returns `question_id` |
| `GET /ask/{id}/events` | SSE stream: steps, tokens, citations, confidence (replayable, `Last-Event-ID`) |
| `POST /handoff` | create a hand-off draft from an abstained answer |
| `GET /desk` · `POST /desk/{id}/decision` | librarian queue; approve, edit or discard |
| `GET /gaps` | content-gap clusters with suggested FAQ entries |
| `GET /quality` · `POST /quality/run` | test-set results; run the suite |
| `GET /answers/{id}/trace` · `GET /answers/{id}/calls` | spans; model-call ledger |
| `GET /healthz` · `GET /metrics` | health; Prometheus metrics |

## Budgets and safety limits

- Per answer: a token cap and a cost cap. The pipeline winds down before either and still writes a grounded answer or abstains.
- Daily service cap and a concurrency cap protect the public demo.
- Demo key: it can ask, hand off and decide drafts; it can't change settings. Admin key is server-side only.

## Deployment

- **Backend:** Docker on Railway, with a volume at `/data` for the database and index. The snapshot and index are built at image build time, so a cold start serves immediately.
- **Frontend:** Vercel, with `NEXT_PUBLIC_API_URL` pointing at Railway.
- **CI:** GitHub Actions runs lint, tests, the evaluation gate in simulated mode, a Docker build with a smoke test, and the frontend build.
