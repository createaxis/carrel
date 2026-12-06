"""Carrel's tools (Tool Design): typed args, clear descriptions, risk class, minimum role, one guarded executor.

Reads run freely. Anything that creates work for a person (hand-offs, FAQ suggestions) is risk "write" and
requires approval, so the executor stages it as a draft under the Allow / Ask / Forbid policies.
"""
from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field

from app.retrieval.hybrid import search
from app.retrieval.index import load_index
from app.tools.registry import ToolContext, ToolSpec, registry

SENT_REPLIES: list[dict[str, Any]] = []  # replies a librarian approved (stand-in for the help-desk system's outbox)
PUBLISHED_FAQS: list[dict[str, Any]] = []  # approved FAQ suggestions (stand-in for a content system)


class SearchArgs(BaseModel):
    query: str = Field(description="what to look for, in plain words")
    library: str = Field(description="library id, e.g. 'essex'")
    k: int = Field(default=6, ge=1, le=10)


class OpenPageArgs(BaseModel):
    url: str = Field(description="URL of an indexed page")


class ReplyArgs(BaseModel):
    library: str
    question: str = Field(description="the patron's question, already redacted")
    reply: str = Field(description="the reply to send to the patron")


class FAQArgs(BaseModel):
    library: str
    title: str
    draft_answer: str
    why: str


async def _search(a: SearchArgs, ctx: ToolContext) -> Any:
    r = search(a.query, a.library, a.k, run_id=ctx.run_id)
    return {"strength": r.strength, "mode": r.mode, "hits": [h.as_dict() | {"text": h.chunk.text[:600]} for h in r.hits]}


async def _open_page(a: OpenPageArgs, ctx: ToolContext) -> Any:
    for li in load_index().by_library.values():
        parts = [c for c in li.chunks if c.url == a.url]
        if parts:
            return {"url": a.url, "question": parts[0].question, "library": parts[0].library_name,
                    "text": "\n".join(c.text for c in parts)}
    return {"error": "page not in the index"}


async def _send_reply(a: ReplyArgs, ctx: ToolContext) -> Any:
    item = {"id": f"RE-{1000 + len(SENT_REPLIES)}", **a.model_dump(), "question_id": ctx.run_id, "status": "sent"}
    SENT_REPLIES.append(item)
    return item


async def _suggest_faq(a: FAQArgs, ctx: ToolContext) -> Any:
    item = {"id": f"FAQ-{100 + len(PUBLISHED_FAQS)}", **a.model_dump()}
    PUBLISHED_FAQS.append(item)
    return json.dumps(item)


def register_builtin_tools() -> None:
    if registry.get("search_library"):
        return
    registry.register(ToolSpec("search_library", "Search one library's own help pages (keywords + meaning). Returns ranked passages "
                               "with their page URL and a retrieval-strength score.", SearchArgs, _search, risk="read",
                               min_role="viewer", timeout_s=20, max_output_chars=12_000))
    registry.register(ToolSpec("open_page", "Read the full text of one indexed library page by URL.", OpenPageArgs, _open_page,
                               risk="read", min_role="viewer", timeout_s=5))
    registry.register(ToolSpec("send_reply", "Send a reply to a patron on the library's behalf. Leaves the system, so a librarian "
                               "must approve it first.", ReplyArgs, _send_reply, risk="write", min_role="operator", requires_approval=True))
    registry.register(ToolSpec("suggest_faq", "Propose a new FAQ entry for librarians to verify and publish.", FAQArgs, _suggest_faq,
                               risk="write", min_role="operator", requires_approval=True))
