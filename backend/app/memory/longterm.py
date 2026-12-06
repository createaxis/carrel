"""Memory Architecture.

  short-term : the conversation thread: earlier questions in the same thread (stored with each question), so
               follow-ups like "and on Sunday?" are understood. The LangGraph checkpointer keeps per-question
               state durable across the librarian-approval pause.
  long-term  : librarian-approved replies, per library (LangGraph store). Recalled for similar new questions and
               offered to the writer as a trusted, staff-verified passage.
  knowledge  : the indexed library pages (app.retrieval).

Writing is selective: only replies a librarian approved are remembered, so memory stays small, trusted and auditable.
"""
from __future__ import annotations

import time
import uuid
from typing import Any

from langgraph.store.base import BaseStore

from app.retrieval.index import tokenize


def ns(library: str) -> tuple[str, ...]:
    return ("approved_replies", library)


async def recall(store: BaseStore, library: str, question: str, min_overlap: float = 0.6) -> dict[str, Any] | None:
    """Best approved reply whose question shares most content words with this one (None if nothing is close)."""
    q = set(tokenize(question))
    if not q:
        return None
    best, best_s = None, 0.0
    for it in await store.asearch(ns(library), limit=500):
        t = set(tokenize(it.value.get("question", "")))
        s = len(q & t) / max(len(q | t), 1)
        if s > best_s:
            best, best_s = it, s
    if best is None or best_s < min_overlap:
        return None
    return {"id": best.key, **best.value, "similarity": round(best_s, 2)}


async def remember(store: BaseStore, library: str, question: str, reply: str, approved_by: str, question_id: str) -> str:
    key = uuid.uuid4().hex[:12]
    await store.aput(ns(library), key, {"question": question[:400], "reply": reply[:1500], "approved_by": approved_by,
                                        "question_id": question_id, "ts": time.time()})
    return key


async def list_memories(store: BaseStore, library: str | None = None) -> list[dict[str, Any]]:
    libs = [library] if library else [n[1] for n in await store.alist_namespaces(prefix=("approved_replies",))]
    out = []
    for lib in libs:
        out += [{"id": i.key, "library": lib, **i.value} for i in await store.asearch(ns(lib), limit=200)]
    return sorted(out, key=lambda m: -m.get("ts", 0))


async def forget(store: BaseStore, library: str, key: str) -> None:
    await store.adelete(ns(library), key)
