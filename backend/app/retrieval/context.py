"""Context assembly (Context Engineering): numbered, token-budgeted passages plus a manifest of what was included and why.

The manifest is shown in the UI ("What the AI was shown") and is the contract for citations: the writer may only
cite [n] for passages listed here.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.ingest.chunk import est_tokens
from app.retrieval.hybrid import Hit
from app.security.guardrails import check_tool_output


@dataclass
class Context:
    text: str
    passages: list[dict]   # included passages: n, chunk_id, url, question, topic, library, text
    manifest: list[dict]   # every candidate: included or dropped, with the reason


def assemble(hits: list[Hit], budget: int) -> Context:
    used, n = 0, 0
    blocks, passages, manifest = [], [], []
    for h in hits:
        c = h.chunk
        body = c.text
        flagged = False
        if not c.trusted:
            g = check_tool_output(body)       # wraps as <untrusted_tool_output> and scores injection
            body, flagged = g.text, True
        t = est_tokens(c.header) + est_tokens(body) + 8
        if used + t > budget:
            manifest.append({**h.as_dict(), "included": False, "reason": "token budget"})
            continue
        n += 1
        used += t
        blocks.append(f"[{n}] {c.header}\n{body}\n(source: {c.url})")
        passages.append({"n": n, "chunk_id": c.id, "url": c.url, "question": c.question, "topic": c.topic,
                         "library": c.library_name, "text": c.text, "trusted": c.trusted})
        manifest.append({**h.as_dict(), "included": True, "n": n, "tokens": t,
                         "reason": "untrusted source: wrapped as data" if flagged else
                                   f"rank {n}: matched {', '.join(h.matched) or 'by meaning'}"})
    return Context("\n\n".join(blocks), passages, manifest)
