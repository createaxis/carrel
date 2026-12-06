# Build plan

Milestones in order. Each ends with something that runs and is tested. Tags in brackets show which of the 10 agentic AI concepts the milestone implements (see `SKILLS.md`); by M6 all ten are live and verified.

## M0: Docs and skeleton [1 Harness, 10 Observability foundations]
- [x] Docs: product, architecture, technologies, skills, data, evaluation, build plan
- [x] Instruction files (`AGENTS.md` root, backend, frontend) and repo skills, including the `agentic-ai-concepts` checklist
- [x] `backend/` (uv project) and `frontend/` (Next.js 16) scaffolds; CI workflow

## M1: Data and index [3 Context, 5 Memory: knowledge base]
- [x] `sources.yaml` with 3 to 4 libraries, robots.txt-checked
- [x] Polite fetcher, then snapshot, cleaner, heading-aware chunker, contextual headers
- [x] Embeddings (live) plus a hashing embedder (keyless); `.npz` index; BM25
- [x] Planted "Demo Library" injection page
- [x] Tests: chunking, dedup, robots compliance, index build in keyless mode

## M2: Answer pipeline [1 Harness, 2 Loop, 3 Context, 4 Tools, 6 Orchestration, 7 Guardrails & Permissions, 10 Observability]
- [x] Agent specs (Writer, Verifier, Router) in `harness/specs.py`; typed tools in the registry
- [x] Privacy filter, attack scoring and router; Allow / Ask / Forbid policies; RBAC
- [x] Hybrid retrieval (RRF and a diversity cap) and context builder with a manifest
- [x] Draft (Claude) with the citation contract; verify (GPT-5.5) per sentence
- [x] Decide: answer, retry once, or abstain plus a hand-off offer; confidence level
- [x] Gateway: ledger, budgets, graceful wind-down; simulated reasoner
- [x] SSE stream with replay; event log
- [x] Tests: each node, budget wind-down, abstention, citation format

## M3: Librarian desk and content gaps [9 Human-in-the-Loop, 5 Memory: long-term, 6 Orchestration]
- [x] Hand-off creation; desk queue; draft reply flow with a human-approval interrupt
- [x] Approve, edit or discard; durable checkpoints
- [x] Gap clustering and suggested FAQ entries
- [x] Long-term memory: approved replies and answer cache; follow-up questions use thread memory
- [x] Tests: approval flow, unique draft ids, gap clustering

## M4: Evaluation [8 Evals]
- [x] About 40-case dataset; deterministic graders plus judge; runner and gate
- [x] Quality API and results file
- [x] CI runs the gate in simulated mode

## M5: Frontend [makes 3, 9 and 10 visible: context manifest, desk approvals, trace and ledger]
- [x] Landing page (what it is, how it works, try it)
- [x] Ask the Library: library switcher, example chips, streaming answer, citations, confidence, hand-off
- [x] Librarian desk: inbox, draft review, gaps
- [x] Quality page
- [x] Under the hood: trace, ledger, context manifest
- [x] Visual QA with screenshots; accessibility pass

## M6: Ship [verify all 10 live]
- [x] Docker image with the index baked in; Railway service, volume and variables
- [x] Vercel project and variables; CORS locked to the site
- [x] Live run of the full test set; fix anything found, with regression tests
- [x] Walk the `agentic-ai-concepts` review gate: all 10 verified in the live app
- [x] Public GitHub repo under `createaxis`; plain-English README with live links
- [ ] 90-second walkthrough recording (optional)

## After ship (outside the repo)
- A one-page proposal (3 features, how we'd measure quality) and the outreach email, kept in the client folder, not in this repo.
