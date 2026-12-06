"""State flowing through the answer pipeline (one question = one LangGraph thread)."""
from __future__ import annotations

from typing import Any, TypedDict


class QState(TypedDict, total=False):
    # input
    question_id: str
    question: str            # as typed (only held in memory for the guard step)
    library: str
    channel: str             # "patron" | "desk"
    principal: str
    role: str
    history: list[str]       # earlier questions in the same conversation thread (short-term memory)
    parent_id: str | None    # desk items: the patron question this hand-off came from
    # working state
    clean_question: str      # redacted
    findings: list[dict[str, Any]]
    memory_hit: dict[str, Any] | None
    route: dict[str, Any]
    attempt: int
    retrieval: dict[str, Any]
    passages: list[dict[str, Any]]
    manifest: list[dict[str, Any]]
    context_text: str
    decide: str
    draft: dict[str, Any] | None
    verification: dict[str, Any] | None
    feedback: str
    # result
    outcome: str             # answer | abstain | handoff | out_of_scope | blocked
    answer: str
    citations: list[dict[str, Any]]
    confidence: str          # high | medium | low
    proposals: list[dict[str, Any]]
    decision: dict[str, Any]
    status: str
