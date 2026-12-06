"""Pipeline nodes. Each node is one small step: traced, timed, and emitting events the UI shows live.

guard → recall → route → retrieve → draft → verify → decide ─┬→ finalize → (desk: review → END) / END
                                     ▲                         │
                                     └─── retry (alt query) ◀──┘
"""
from __future__ import annotations

import functools
import time
from collections.abc import Awaitable, Callable
from typing import Any

from langgraph.config import get_stream_writer
from langgraph.store.base import BaseStore
from langgraph.types import interrupt

from app.config import get_settings
from app.harness.specs import HARNESS_VERSION
from app.ingest.sources import library as get_library
from app.llm import reasoner
from app.llm.gateway import BudgetExceeded, ledger
from app.llm.schemas import Draft, Route
from app.memory import longterm
from app.observability.metrics import APPROVALS, GUARDRAIL_BLOCKS, NODE_LATENCY, OUTCOMES, STRENGTH, VERDICTS
from app.observability.tracing import span
from app.pipeline.state import QState
from app.retrieval.context import assemble
from app.retrieval.hybrid import search
from app.security.guardrails import check_output
from app.security.privacy import screen_question
from app.tools.registry import ToolContext, registry


def emit(event: dict[str, Any]) -> None:
    try:
        get_stream_writer()({"ts": time.time(), **event})
    except Exception:  # outside a graph run
        pass


def node(name: str) -> Callable[[Callable[..., Awaitable[dict]]], Callable[..., Awaitable[dict]]]:
    def deco(fn: Callable[..., Awaitable[dict]]) -> Callable[..., Awaitable[dict]]:
        @functools.wraps(fn)
        async def wrapper(state: Any, *args: Any, **kwargs: Any) -> dict:
            t0 = time.perf_counter()
            emit({"type": "node_start", "node": name})
            with span(f"node.{name}", kind="node", **{"graph.node": name}):
                try:
                    out = await fn(state, *args, **kwargs)
                finally:
                    NODE_LATENCY.labels(name).observe(time.perf_counter() - t0)
            emit({"type": "node_end", "node": name, "ms": round((time.perf_counter() - t0) * 1000)})
            return out
        return wrapper
    return deco


def _budget_used(qid: str) -> float:
    s, t = get_settings(), ledger.totals(qid)
    return max((t["input_tokens"] + t["output_tokens"]) / max(1, s.answer_token_budget), t["cost_usd"] / max(1e-9, s.answer_cost_budget_usd))


# ------------------------------------------------------------------ 1. guard (Guardrails & Permissions)

@node("guard")
async def guard(state: QState) -> dict:
    # the question arrives already redacted (see RunManager.start); here we screen it for attacks and policy
    g = screen_question(state["question"])
    findings = [*state.get("findings", []), *[f.__dict__ for f in g.findings if not f.rule.startswith("pii.")]]
    for f in findings:
        GUARDRAIL_BLOCKS.labels("input", f["rule"]).inc()
    emit({"type": "guard", "allowed": g.allowed, "findings": findings,
          "redacted": any(f["rule"].startswith("pii.") for f in findings)})
    if not g.allowed:
        return {"clean_question": g.text, "findings": findings, "outcome": "blocked",
                "answer": "I can't help with that request. Ask me anything about the library's services and policies."}
    return {"clean_question": g.text, "findings": findings, "attempt": 0}


def after_guard(state: QState) -> str:
    return "finalize" if state.get("outcome") == "blocked" else "recall"


# ------------------------------------------------------------------ 2. recall (Memory Architecture)

@node("recall")
async def recall(state: QState, *, store: BaseStore) -> dict:
    hit = await longterm.recall(store, state["library"], state["clean_question"])
    emit({"type": "memory", "history": len(state.get("history") or []), "approved_reply": hit and
          {"question": hit["question"], "similarity": hit["similarity"]}})
    return {"memory_hit": hit}


# ------------------------------------------------------------------ 3. route (Orchestration Patterns)

@node("route")
async def route(state: QState) -> dict:
    try:
        r = await reasoner.route(state["question_id"], state["clean_question"], state.get("history") or [])
    except BudgetExceeded:  # out of budget before we even start: search with the question as typed
        r = Route(route="answer", reason="budget reached; routing skipped", search_query=state["clean_question"],
                  alt_query=state["clean_question"])
    emit({"type": "route", **r.model_dump()})
    out: dict[str, Any] = {"route": r.model_dump()}
    if r.route == "handoff":
        out.update(outcome="handoff", answer="This depends on your own library account, so a librarian should check it for you. "
                                             "I can pass your question to the library team.")
    elif r.route == "out_of_scope":
        out.update(outcome="out_of_scope", answer="I can only help with questions about this library: borrowing, opening hours, "
                                                  "access to resources, services and policies.")
    return out


def after_route(state: QState) -> str:
    return "finalize" if state.get("outcome") in ("handoff", "out_of_scope") else "retrieve"


# ------------------------------------------------------------------ 4. retrieve (Context Engineering + Tool Design)

@node("retrieve")
async def retrieve(state: QState) -> dict:
    s = get_settings()
    attempt = state.get("attempt", 0) + 1
    r = state["route"]
    query = r["search_query"] if attempt == 1 else f"{r['search_query']} {r['alt_query']}"
    k = s.retrieve_k if attempt == 1 else s.retrieve_k + 4  # the retry widens the net
    with span("tool.search_library", kind="tool", **{"tool.name": "search_library", "policy.decision": "allow"}):
        res = search(query, state["library"], k, run_id=state["question_id"])
    STRENGTH.observe(res.strength)
    hits = res.hits
    ctx = assemble(hits, s.context_token_budget)
    passages, manifest, text = ctx.passages, ctx.manifest, ctx.text
    hit = state.get("memory_hit")
    if hit:  # long-term memory: a librarian-approved reply is offered as one more (trusted) passage
        n = len(passages) + 1
        passages = [*passages, {"n": n, "chunk_id": f"memory:{hit['id']}", "url": "", "question": hit["question"],
                                "topic": "Librarian-approved reply", "library": "Library staff", "text": hit["reply"], "trusted": True}]
        text += f"\n\n[{n}] Library staff › Librarian-approved reply › {hit['question']}\n{hit['reply']}"
        manifest = [*manifest, {"chunk_id": f"memory:{hit['id']}", "included": True, "n": n, "reason": "approved by a librarian earlier"}]
    emit({"type": "retrieval", "attempt": attempt, "query": query, "mode": res.mode, "strength": res.strength,
          "manifest": manifest})
    return {"attempt": attempt, "retrieval": {"strength": res.strength, "mode": res.mode, "query": query},
            "passages": passages, "manifest": manifest, "context_text": text}


# ------------------------------------------------------------------ 5. draft (Harness: Writer)

@node("draft")
async def draft(state: QState) -> dict:
    s = get_settings()
    strong = state["retrieval"]["strength"] >= s.min_strength or state.get("memory_hit")
    if not strong or not state.get("passages") or _budget_used(state["question_id"]) >= 0.7:
        emit({"type": "draft", "skipped": True, "reason": "No passage matches the question well enough to answer from."})
        return {"draft": None}
    lib = get_library(state["library"])
    try:
        d = await reasoner.draft(state["question_id"], state["clean_question"], state.get("context_text", ""), state["passages"],
                                 lib.name if lib else state["library"], desk=state.get("channel") == "desk",
                                 feedback=state.get("feedback", ""))
    except BudgetExceeded:
        emit({"type": "draft", "skipped": True, "reason": "Budget reached before an answer could be written."})
        return {"draft": None}
    valid = {p["n"] for p in state["passages"]}
    for sent in d.sentences:  # citations may only point at passages that were actually provided
        sent.citations = [n for n in sent.citations if n in valid]
    emit({"type": "draft", "skipped": False, "answerable": d.answerable, "sentences": [x.model_dump() for x in d.sentences],
          "note": d.note})
    return {"draft": d.model_dump()}


def after_draft(state: QState) -> str:
    d = state.get("draft")
    return "verify" if d and d.get("answerable") and d.get("sentences") else "decide"


# ------------------------------------------------------------------ 6. verify (second vendor; Guardrails + Evals in the loop)

@node("verify")
async def verify(state: QState) -> dict:
    d = Draft.model_validate(state["draft"])
    try:
        v, model = await reasoner.verify(state["question_id"], d, state["passages"])
    except Exception as exc:  # outage or budget: unchecked text must never go out, so everything counts as unverified
        emit({"type": "verify", "verifier": "unavailable", "error": type(exc).__name__, "verdicts": []})
        return {"verification": {"verdicts": [{"index": i, "verdict": "unsupported", "note": "Verifier unavailable."}
                                              for i in range(len(d.sentences))], "summary": "Verifier unavailable", "model": "unavailable"}}
    for x in v.verdicts:
        VERDICTS.labels(x.verdict).inc()
    emit({"type": "verify", "verifier": model, "verdicts": [x.model_dump() for x in v.verdicts], "summary": v.summary})
    return {"verification": {**v.model_dump(), "model": model}}


# ------------------------------------------------------------------ 7. decide (Loop Engineering)

@node("decide")
async def decide(state: QState) -> dict:
    s = get_settings()
    d, v = state.get("draft"), state.get("verification")
    attempt = state.get("attempt", 1)
    verdicts = {x["index"]: x["verdict"] for x in (v or {}).get("verdicts", [])} if d else {}
    sents = (d or {}).get("sentences", [])
    supported = [i for i in range(len(sents)) if verdicts.get(i) == "supported"]
    ratio = len(supported) / len(sents) if sents else 0.0
    can_retry = attempt < s.max_attempts and _budget_used(state["question_id"]) < 0.6
    if d and sents and ratio >= s.supported_ratio_to_answer:
        decision = "answer"
    elif can_retry:
        decision = "retry"
    elif d and supported:  # keep only what the second model confirmed
        d = {**d, "sentences": [sents[i] for i in supported]}
        decision = "answer_partial"
    else:
        decision = "abstain"
    problems = "; ".join(f"sentence {x['index']}: {x['note']}" for x in (v or {}).get("verdicts", []) if x["verdict"] != "supported")
    emit({"type": "decide", "decision": decision, "attempt": attempt, "supported": len(supported), "total": len(sents)})
    out: dict[str, Any] = {"decide": decision}
    if decision == "retry":
        out["feedback"] = problems or "The first search didn't find a good match; try the alternative wording."
        emit({"type": "loop", "attempt": attempt + 1, "reason": out["feedback"]})
    elif decision in ("answer", "answer_partial"):
        out.update(outcome="answer", draft=d, confidence=_confidence(state, decision, attempt))
    else:
        out.update(outcome="abstain", answer="I couldn't find this in the library's pages, so I won't guess. "
                                             "I can pass your question to a librarian.")
    return out


def _confidence(state: QState, decision: str, attempt: int) -> str:
    strength = state["retrieval"]["strength"]
    if decision == "answer" and attempt == 1 and strength >= 0.6:
        return "high"
    return "medium" if decision == "answer" else "low"


def after_decide(state: QState) -> str:
    return "retrieve" if state.get("decide") == "retry" else "finalize"


# ------------------------------------------------------------------ 8. finalize (stream + output check + record)

@node("finalize")
async def finalize(state: QState) -> dict:
    outcome = state.get("outcome", "abstain")
    citations: list[dict] = []
    if outcome == "answer":
        d = Draft.model_validate(state["draft"])
        used = sorted({n for x in d.sentences for n in x.citations})
        by_n = {p["n"]: p for p in state["passages"]}
        renum = {n: i + 1 for i, n in enumerate(used)}  # renumber citations 1..k in order of use
        for x in d.sentences:
            x.citations = [renum[n] for n in x.citations if n in renum]
        text = d.render()
        citations = [{"n": renum[n], "url": by_n[n]["url"], "question": by_n[n]["question"], "library": by_n[n]["library"],
                      "topic": by_n[n]["topic"], "excerpt": by_n[n]["text"][:400]} for n in used if n in by_n]
    else:
        text = state.get("answer", "")
    g = check_output(text)
    if not g.allowed:
        outcome, text, citations = "abstain", "I can't share that answer. Please contact the library directly.", []
    # stream the *verified* answer: the patron only ever sees text the second model has checked
    for i in range(0, len(text), 14):
        emit({"type": "token", "text": text[i:i + 14]})
    OUTCOMES.labels(state.get("channel", "patron"), outcome).inc()
    out = {"outcome": outcome, "answer": text, "citations": citations, "confidence": state.get("confidence", "low"),
           "status": "done"}
    emit({"type": "answer", **{k: out[k] for k in ("outcome", "answer", "citations", "confidence")},
          "handoff_offered": outcome in ("abstain", "handoff"), "harness": HARNESS_VERSION})
    if state.get("channel") == "desk":
        out["status"] = "needs_review"
    return out


def after_finalize(state: QState) -> str:
    return "review" if state.get("channel") == "desk" else "end"


# ------------------------------------------------------------------ 9. review (Human-in-the-Loop)

@node("review")
async def review(state: QState, *, store: BaseStore) -> dict:
    tctx = ToolContext(run_id=state["question_id"], principal=state["principal"], role="operator", store=store, id_prefix="")
    reply = state.get("answer", "") if state.get("outcome") == "answer" else ""
    staged = await registry.execute("send_reply", {"library": state["library"], "question": state["clean_question"],
                                                   "reply": reply or "(write a reply)"}, tctx)
    proposal = tctx.proposals[0] if tctx.proposals else {"id": "act_1", "tool": "send_reply", "args": {}, "policy": staged.policy}
    decision = interrupt({"type": "review", "proposals": [proposal], "draft": reply, "citations": state.get("citations", []),
                          "note": (state.get("draft") or {}).get("note", "")})
    action = decision.get("action", "discard")  # approve | discard
    final_reply = (decision.get("reply") or reply).strip()
    APPROVALS.labels(action).inc()
    result: dict[str, Any] = {"action": action, "by": decision.get("by", "librarian"), "edited": final_reply != reply}
    if action == "approve" and final_reply:
        args = {**proposal["args"], "reply": final_reply}
        sent = await registry.run_approved("send_reply", args, tctx)
        result["sent"] = sent.ok
        # long-term memory: approved replies become trusted examples for similar future questions
        await longterm.remember(store, state["library"], state["clean_question"], final_reply, result["by"], state["question_id"])
    emit({"type": "reviewed", **result})
    return {"decision": result, "status": "done", "answer": final_reply if action == "approve" else state.get("answer", "")}
