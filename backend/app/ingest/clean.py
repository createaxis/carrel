"""Turn a public FAQ page into clean structured text: question, answer (paragraphs and lists kept), topics."""
from __future__ import annotations

import re

from selectolax.lexbor import LexborHTMLParser

_WS = re.compile(r"[ \t ]+")
_BLOCK = {"p", "li", "h2", "h3", "h4", "tr", "div", "br"}


def _text_with_blocks(node) -> str:
    """Text that keeps paragraph and list structure (one line per block, '- ' for list items)."""
    lines: list[str] = []
    for el in list(node.css("script, style")):  # collect first, then remove: mutating during traversal crashes lexbor
        el.decompose()
    for el in node.css("p, li, h2, h3, h4, tr"):
        t = _WS.sub(" ", el.text(separator=" ", strip=True)).strip()
        if not t:
            continue
        lines.append(("- " if el.tag == "li" else "") + t)
    if not lines:  # answer written as bare text with <br>s
        lines = [ln.strip() for ln in node.text(separator="\n").splitlines() if ln.strip()]
    out, seen = [], set()
    for ln in lines:  # nested <p> inside <li> etc. can repeat text
        key = ln.lstrip("- ")
        if key not in seen:
            seen.add(key)
            out.append(_WS.sub(" ", ln))
    return "\n".join(out)


def parse_faq_page(html: str, url: str) -> dict | None:
    doc = LexborHTMLParser(html)
    title = doc.css_first("title")
    question = re.sub(r"\s+", " ", title.text() if title else "").strip()
    question = re.sub(r"\s+-\s+[^-]+$", "", question).removeprefix("Q.").strip()  # drop " - Site name"
    body = doc.css_first(".s-la-faq-answer-body") or doc.css_first(".s-la-faq-answer")
    if not question or body is None:
        return None
    answer = _text_with_blocks(body)
    answer = re.sub(r"^Answer\s*\n?", "", answer).strip()
    topics = sorted({t.text(strip=True) for t in doc.css(".s-la-faq-topics a") if t.text(strip=True)})
    return {"url": url, "question": question, "answer": answer, "topics": topics}
