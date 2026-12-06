"""Chunking with contextual headers: every chunk says which library, topic and question it belongs to.

FAQ answers are short, so most pages are one chunk. Long answers split on line boundaries at ~350 tokens with
~15% overlap, so a chunk still makes sense when read alone.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

TARGET_TOKENS = 350
OVERLAP = 0.15


def est_tokens(text: str) -> int:
    return max(1, len(text) // 4)


@dataclass(frozen=True)
class Chunk:
    id: str
    library: str
    library_name: str
    url: str
    question: str
    topic: str
    text: str
    trusted: bool = True

    @property
    def header(self) -> str:
        return f"{self.library_name} › {self.topic} › {self.question}"

    @property
    def contextual(self) -> str:
        return f"{self.header}\n{self.text}"

    def to_dict(self) -> dict:
        return asdict(self)


def chunk_page(page: dict, library_name: str, page_id: str, trusted: bool = True) -> list[Chunk]:
    topic = (page.get("topics") or ["General"])[0]
    lines = [ln for ln in page["answer"].splitlines() if ln.strip()]
    pieces: list[list[str]] = [[]]
    size = 0
    for ln in lines:
        t = est_tokens(ln)
        if size + t > TARGET_TOKENS and pieces[-1]:
            keep = pieces[-1][-max(1, int(len(pieces[-1]) * OVERLAP)):]  # overlap: carry the last lines forward
            pieces.append(list(keep))
            size = sum(est_tokens(x) for x in keep)
        pieces[-1].append(ln)
        size += t
    return [Chunk(id=f"{page['library']}:{page_id}:{i}", library=page["library"], library_name=library_name,
                  url=page["url"], question=page["question"], topic=topic, text="\n".join(p), trusted=trusted)
            for i, p in enumerate(pieces) if p]
