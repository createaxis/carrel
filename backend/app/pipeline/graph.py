"""The answer pipeline as an explicit LangGraph state machine (Orchestration + Loop Engineering).

Bounded loop: at most `max_attempts` passes through retrieve → draft → verify → decide; then answer or abstain.
Desk questions pause at `review` (interrupt) until a librarian approves or discards the drafted reply.
"""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.pipeline import nodes
from app.pipeline.state import QState


def build_graph(checkpointer: Any, store: Any) -> Any:
    g = StateGraph(QState)
    for name in ("guard", "recall", "route", "retrieve", "draft", "verify", "decide", "finalize", "review"):
        g.add_node(name, getattr(nodes, name))
    g.add_edge(START, "guard")
    g.add_conditional_edges("guard", nodes.after_guard, {"finalize": "finalize", "recall": "recall"})
    g.add_edge("recall", "route")
    g.add_conditional_edges("route", nodes.after_route, {"finalize": "finalize", "retrieve": "retrieve"})
    g.add_edge("retrieve", "draft")
    g.add_conditional_edges("draft", nodes.after_draft, {"verify": "verify", "decide": "decide"})
    g.add_edge("verify", "decide")
    g.add_conditional_edges("decide", nodes.after_decide, {"retrieve": "retrieve", "finalize": "finalize"})
    g.add_conditional_edges("finalize", nodes.after_finalize, {"review": "review", "end": END})
    g.add_edge("review", END)
    return g.compile(checkpointer=checkpointer, store=store, name="carrel")


TOPOLOGY = {
    "nodes": ["guard", "recall", "route", "retrieve", "draft", "verify", "decide", "finalize", "review"],
    "edges": [["guard", "recall"], ["guard", "finalize"], ["recall", "route"], ["route", "retrieve"], ["route", "finalize"],
              ["retrieve", "draft"], ["draft", "verify"], ["draft", "decide"], ["verify", "decide"], ["decide", "retrieve"],
              ["decide", "finalize"], ["finalize", "review"]],
}
