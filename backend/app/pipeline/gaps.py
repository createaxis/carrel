"""Content gaps (Loop Engineering: learn): questions the pages couldn't answer become suggested FAQ entries.

Clusters abstained patron questions per library by word overlap, drafts one FAQ suggestion per cluster on request
(Gap writer agent), and stages it under the Ask policy: a librarian approves before anything is "published".
"""
from __future__ import annotations

import uuid
from typing import Any

from app.ingest.sources import library as get_library
from app.llm import reasoner
from app.retrieval.index import tokenize
from app.tools.registry import ToolContext, registry

SUGGESTIONS: dict[str, dict[str, Any]] = {}


def cluster(questions: list[dict[str, Any]], threshold: float = 0.34) -> list[dict[str, Any]]:
    groups: list[dict[str, Any]] = []
    for q in questions:
        toks = set(tokenize(q["question"]))
        best, best_s = None, 0.0
        for g in groups:
            if g["library"] != q["library"]:
                continue
            s = len(toks & g["tokens"]) / max(len(toks | g["tokens"]), 1)
            if s > best_s:
                best, best_s = g, s
        if best is not None and best_s >= threshold:
            best["questions"].append(q["question"])
            best["ids"].append(q["id"])
            best["tokens"] |= toks
        else:
            groups.append({"library": q["library"], "questions": [q["question"]], "ids": [q["id"]], "tokens": toks})
    out = []
    for g in sorted(groups, key=lambda g: -len(g["questions"])):
        key = f"{g['library']}:{sorted(g['tokens'])[:6]}"
        sug = next((s for s in SUGGESTIONS.values() if s["cluster_key"] == key), None)
        out.append({"library": g["library"], "count": len(g["questions"]), "questions": g["questions"][:5], "ids": g["ids"][:20],
                    "topic": " ".join(sorted(g["tokens"], key=len, reverse=True)[:3]), "cluster_key": key, "suggestion": sug})
    return out


async def suggest(cluster_key: str, library: str, questions: list[str], principal: str) -> dict[str, Any]:
    sid = "gap_" + uuid.uuid4().hex[:8]
    lib = get_library(library)
    s = await reasoner.suggest_faq(sid, questions[:8], lib.name if lib else library)
    tctx = ToolContext(run_id=sid, principal=principal, role="operator")
    res = await registry.execute("suggest_faq", {"library": library, "title": s.title, "draft_answer": s.draft_answer, "why": s.why}, tctx)
    item = {"id": sid, "cluster_key": cluster_key, "library": library, **s.model_dump(), "status": "staged" if res.proposed else "error",
            "policy": res.policy, "args": tctx.proposals[0]["args"] if tctx.proposals else {}}
    SUGGESTIONS[sid] = item
    return item


async def decide(sid: str, action: str, by: str) -> dict[str, Any]:
    item = SUGGESTIONS.get(sid)
    if not item or item["status"] != "staged":
        raise ValueError("suggestion is not waiting for a decision")
    if action == "approve":
        await registry.run_approved("suggest_faq", item["args"], ToolContext(run_id=sid, principal=by, role="operator"))
        item["status"] = "published"
    else:
        item["status"] = "discarded"
    item["decided_by"] = by
    return item
