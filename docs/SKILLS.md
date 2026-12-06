# Skills this project demonstrates

What a reviewer can verify in the code and the live demo, and where to look. Each item is shown through working behaviour, not claimed.

## The 10 agentic AI concepts, and how Carrel implements each

Every feature in Carrel is built on these ten concepts (reference: `CreateAxisUpdate/aiconcepts/Agentic-AI-Concepts.html`). This section is the engineering contract: when you build or change anything, check it against all ten (see the `agentic-ai-concepts` skill). Client-facing text (UI, emails, proposals) describes the *behaviour* and never lists the concept names.

| # | Concept | In one line | How Carrel implements it | Where in code | How to verify |
|---|---|---|---|---|---|
| 1 | **Harness Engineering** | Wrap the model with the right instructions, tools, context and rules | Versioned agent specs for **Writer**, **Verifier**, **Router**, **Desk drafter** and **Gap writer**: role, rules ("only use these sources; cite every fact; say when you don't know"), allowed tools, model, budgets, output schema. Global rules apply to every agent. | `backend/app/harness/specs.py` | `/api/v1/meta` lists agents and the harness version; tests assert every agent has rules and an output schema |
| 2 | **Loop Engineering** | Plan → Act → Observe → Learn until the goal is met | The answer loop: retrieve → draft → **verify** → if any sentence is unsupported, rewrite the query, widen retrieval and redraft (at most one retry) → else abstain. Bounded by attempts, tokens and dollars, with a graceful wind-down. Learn: failures feed content gaps and the test set. | `backend/app/pipeline/graph.py`, `decide.py` | A trace shows `retry · attempt 2`; budget tests prove it never ends empty |
| 3 | **Context Engineering** | Put exactly the right data, rules and history in front of the LLM | Hybrid retrieval (BM25 + vectors, RRF), a per-page diversity cap, a contextual header on each chunk (library › page › section), a token-budgeted context builder with pinned rules, and a **context manifest** recording what was included or dropped and why | `backend/app/retrieval/` (`fuse.py`, `context.py`) | The "What the model saw" panel; tests for budget, compaction and the diversity cap |
| 4 | **Tool Design** | Clear, typed tools the agent can pick and call correctly | Typed tools `search_library`, `open_page`, `create_handoff`, `suggest_faq`: clear names and descriptions, Pydantic args, risk class, minimum role, timeout, retries for reads only, output truncation. One guarded executor (permission → validate → policy → run → sanitise). Tool names come from the registry. | `backend/app/tools/registry.py`, `builtin.py` | A test that tool specs sent to models use registry names; tool events in the timeline |
| 5 | **Memory Architecture** | Short-term, long-term and a knowledge base: read before answering, write after | **Short-term:** the conversation thread (follow-ups like "and on Sunday?") in the LangGraph checkpointer. **Long-term:** answered-question cache and librarian-approved replies, reused as trusted examples. **Knowledge base:** the indexed library pages. | `backend/app/memory/`, checkpointer in `main.py` | A follow-up question resolves correctly; an approved desk reply is recalled for a similar question |
| 6 | **Orchestration Patterns** | An orchestrator assigns work to specialist agents and combines the results | A **router** sends each question down one path: answer (Writer → Verifier), hand-off (account-specific), or out of scope. The desk flow chains Drafter → Verifier → human. The gap flow clusters questions, then the Gap writer drafts entries. | `backend/app/pipeline/graph.py`, `desk.py`, `gaps.py` | The graph view in "Under the hood"; router test cases in the eval set |
| 7 | **Guardrails & Permissions** | Safety checks plus access checks before anything executes | **Guardrails:** patron privacy redaction (names, emails, phones, card numbers with checksum), prompt-attack scoring before any model call, retrieved text wrapped as untrusted data, output check (no leaked private data, every claim cited). **Permissions:** API-key roles (viewer < operator < admin), Allow / Ask / Forbid policy per tool (hand-offs and FAQ suggestions are *Ask*), rate limits and spend caps. | `backend/app/security/` (`privacy.py`, `guards.py`, `auth.py`, `policies.py`) | Privacy and injection eval cases at 100%; RBAC tests |
| 8 | **Evals for Agents** | Score outputs with rules and metrics, then refine prompts, tools and policies | About 40 patron-style cases in six groups; deterministic graders (facts, citations, abstention, privacy, injection) at 70% plus a GPT-5.5 judge at 30%; a CI gate; live per-answer checks (retrieval strength + sentence verification) | `backend/app/evals/`, `docs/EVALUATION.md` | The Quality page; the CI job "Eval gate" |
| 9 | **Human-in-the-Loop** | A person sets goals and reviews output before it's trusted | Patron hand-offs become **drafts**, never sent automatically. On the librarian desk the workflow pauses with `interrupt()`, and the librarian approves, edits or discards; the run resumes from a durable checkpoint. Edits are stored as feedback and reused in long-term memory. FAQ suggestions need a librarian's approval. | `backend/app/pipeline/desk.py` | The desk approval flow test; a pending draft survives a restart |
| 10 | **Observability & Tracing** | Logs, metrics and traces at every step to debug and optimise | OpenTelemetry spans (GenAI attributes) for every node, model call and tool call, with OTLP export; a model-call **ledger** (purpose, model, tokens, latency, cost, full prompt); Prometheus metrics (answers, abstentions, verifier verdicts, cost); structlog JSON logs carrying trace and question ids; replayable event log | `backend/app/observability/`, `backend/app/llm/gateway.py` | "Under the hood": trace waterfall and ledger; `/metrics` |

## Retrieval and grounding

| Skill | Where it shows |
|---|---|
| Domain-aware ingestion: polite crawling, robots.txt, attribution, snapshotting | `backend/app/ingest/`, `docs/DATA.md` |
| Chunking that keeps meaning: heading-aware splits and contextual headers | `backend/app/ingest/chunk.py` |
| Hybrid search: BM25 plus vectors, reciprocal rank fusion, per-page diversity | `backend/app/retrieval/` |
| Context budgeting: ranked, token-capped context with an inspectable manifest | `backend/app/retrieval/context.py`; the "What the model saw" panel |
| Citation discipline: every factual sentence linked to a chunk, enforced and checked | the draft prompt plus the verifier; tests on citation format |
| Knowing when not to answer: retrieval-strength thresholds and verifier-driven abstention | `backend/app/pipeline/decide.py`; the no-answer test cases |

## Agent workflow design

| Skill | Where it shows |
|---|---|
| Explicit, bounded workflows: a state machine with at most one retry, then abstain | `backend/app/pipeline/graph.py` |
| Routing: answerable vs. account-specific vs. out of scope | the `router` node |
| Tool design: typed tools (search, open page, create hand-off) behind one guarded executor | `backend/app/tools/` |
| Human approval: staff drafts pause the workflow and resume after approve, edit or discard | the librarian desk; a durable checkpoint |
| Cross-vendor verification: a second model from another company checks each answer sentence by sentence | the `verify` node; the "Checked by GPT-5.5" badge |
| Turning failures into product value: clustering unanswered questions into suggested FAQ entries | `backend/app/pipeline/gaps.py`; the Content gaps tab |

## Safety, privacy and trust

| Skill | Where it shows |
|---|---|
| Patron privacy: redaction before any model call or log | `backend/app/security/privacy.py`; privacy test cases |
| Prompt-injection resistance: page text treated as data; a planted attack page in the snapshot | `backend/app/security/guards.py`; the injection test case |
| Least privilege: a demo key that can't change settings; admin key server-side only | `backend/app/security/auth.py` |

## Quality and evaluation

| Skill | Where it shows |
|---|---|
| A test set built from realistic patron questions, with expected sources and must-not-say lists | `backend/app/evals/dataset.yaml` |
| Graded metrics: answer correctness, citation precision, abstention accuracy, privacy, injection | `backend/app/evals/runner.py`; the Quality page |
| A model-graded judge combined with deterministic checks | the runner (deterministic 70% / judge 30%) |
| Regression discipline: bugs found in live runs become tests | `backend/tests/` |
| A CI quality gate | `.github/workflows/ci.yml` |

## Cost, speed and operations

| Skill | Where it shows |
|---|---|
| Per-call cost ledger with the full prompt and response | the "Under the hood" ledger |
| Budgets with graceful wind-down (never an empty answer) | `backend/app/llm/gateway.py` |
| Streaming UX: steps, then tokens, then citations | `GET /ask/{id}/events`; the Ask page |
| Tracing and metrics: OpenTelemetry spans, Prometheus, structured logs | `backend/app/observability/` |
| Production deployment: Docker, Railway, Vercel, environment-only secrets | `backend/Dockerfile`; deploy skill |

## Product and communication

| Skill | Where it shows |
|---|---|
| Designing for librarians, not generic chat: hand-offs, drafts, content gaps | the Librarian desk |
| Plain-English writing for non-technical readers | answer style; README |
| A clean, accessible UI | the frontend; keyboard and reduced-motion support |
