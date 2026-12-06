---
name: agentic-ai-concepts
description: Mandatory checklist of the 10 agentic AI concepts (harness, loop, context, tools, memory, orchestration, guardrails & permissions, evals, human-in-the-loop, observability) to apply when designing, building or reviewing ANY Carrel feature. Use before writing code for a new feature, when reviewing a change, and before shipping.
---

# Apply the 10 agentic AI concepts

Source: `CreateAxisUpdate/aiconcepts/Agentic-AI-Concepts.html`. Carrel's concrete mapping is in `docs/SKILLS.md`.

For every new feature or change, walk through all ten. Write the answers in the PR description, then build what's missing. Skip a concept only with a one-line reason.

| # | Concept | Ask yourself | Carrel's standard |
|---|---|---|---|
| 1 | **Harness Engineering** | Does this agent have a versioned spec: role, rules, allowed tools, model, budgets, output schema? | A new agent or prompt goes in `app/harness/specs.py`, never inline in a node. |
| 2 | **Loop Engineering** | What's the plan → act → observe → learn cycle? What stops it? | At most 1 retry; stop on attempts, tokens or dollars; wind down gracefully; never return empty. |
| 3 | **Context Engineering** | What exactly does the model see, and why? Is it budgeted and recorded? | Use the context builder: pinned rules, ranked chunks with headers, token cap, manifest emitted as an event. |
| 4 | **Tool Design** | Is each tool typed, named clearly, risk-classed and behind the guarded executor? | Register in `app/tools/registry.py`, with Pydantic args, min role, timeout and output cap. Names come from the registry. |
| 5 | **Memory Architecture** | What's read before answering and written after? Short-term, long-term or knowledge base? | Thread state in the checkpointer; approved replies and the answer cache in the store; pages in the index. |
| 6 | **Orchestration Patterns** | Which agent does what, and who routes and combines? | The router picks a path; specialists stay single-purpose; flows are explicit LangGraph edges. |
| 7 | **Guardrails & Permissions** | Is input redacted and screened, retrieved text marked untrusted, output checked? Who is allowed to do this? | Privacy filter first; attacks blocked before any model call; Allow / Ask / Forbid for each side-effecting tool; RBAC on the route. |
| 8 | **Evals for Agents** | How will we know it works, and keeps working? | Add cases to `app/evals/dataset.yaml`; the gate stays green; live-run bugs become tests. |
| 9 | **Human-in-the-Loop** | Where does a person approve before anything is trusted or sent? | Side effects are staged drafts; `interrupt()` and resume from a checkpoint; edits stored as feedback. |
| 10 | **Observability & Tracing** | Can we see every step, its cost and why it failed? | A span per node, model call and tool call; a ledger entry per model call; metrics; replayable events. |

## Review gate

Before merging, confirm:
- [ ] All 10 rows answered in the PR description
- [ ] Tests cover the new behaviour; evals pass
- [ ] Trace and ledger show the new steps correctly
- [ ] Client-facing copy describes behaviour only; no concept names in UI, emails or proposals
