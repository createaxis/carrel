"""Loads the built index (chunks + vectors + meta) and BM25 per library. Read-only at runtime."""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from app.ingest.chunk import Chunk
from app.ingest.sources import INDEX

_TOKEN = re.compile(r"[a-z0-9][a-z0-9\-]*")
_PLACEHOLDER = re.compile(r"\[[A-Z_]+\]")  # redaction placeholders like [NAME] or [CARD] carry no meaning for search
STOP = set(("a an the and or of to in on for with is are was were be by as at from this that it its into can i my me do does "
            "how what when where which who why will would should could you your we our us there their they please much many "
            "long get got library libraries hi hello thanks thank doesn don didn isn have has had need want like just also "
            "im someone something else").split())  # "library" is noise in a library's own index
SYNONYMS = {"alumnus": "alumni", "alumna": "alumni", "alumnae": "alumni", "alum": "alumni", "chromebooks": "chromebook",
            "pc": "computer", "pcs": "computer", "notebook": "laptop"}


def stem(t: str) -> str:
    """Tiny, predictable stemmer: books/booked/booking → book; studies → study; keeps 'alumnus', 'access', 'campus'."""
    if t.endswith("ies") and len(t) > 4:
        return t[:-3] + "y"
    for suf in ("ing", "ed", "es", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 3 and not t.endswith(("ss", "us", "is")):
            t = t[: -len(suf)]
            break
    return t[:-1] if t.endswith("e") and len(t) > 4 else t


def tokenize(text: str) -> list[str]:
    out = []
    for t in _TOKEN.findall(_PLACEHOLDER.sub(" ", text).lower()):
        t = t.strip("-")
        if t in STOP or len(t) < 2:
            continue
        out.append(stem(SYNONYMS.get(t, t)))
    return out


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.4, b: float = 0.75) -> None:
        self.docs, self.k1, self.b = docs, k1, b
        self.avgdl = sum(map(len, docs)) / max(len(docs), 1)
        df: Counter[str] = Counter()
        for d in docs:
            df.update(set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = [Counter(d) for d in docs]

    def scores(self, q: list[str]) -> list[tuple[float, tuple[str, ...]]]:
        out = []
        for tf, doc in zip(self.tf, self.docs, strict=True):
            score, matched = 0.0, []
            for t in q:
                if t in tf:
                    f = tf[t]
                    score += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(doc) / self.avgdl))
                    matched.append(t)
            out.append((score, tuple(dict.fromkeys(matched))))
        return out


@dataclass
class LibraryIndex:
    chunks: list[Chunk]
    vectors: np.ndarray
    bm25: BM25


@dataclass
class Index:
    meta: dict
    by_library: dict[str, LibraryIndex]

    @property
    def embedder(self) -> str:
        return self.meta.get("embedder", "hashing-768")


@lru_cache
def load_index() -> Index:
    meta = json.loads((INDEX / "meta.json").read_text(encoding="utf-8"))
    rows = [json.loads(ln) for ln in (INDEX / "chunks.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    chunks = [Chunk(**r) for r in rows]
    vecs = np.load(INDEX / "vectors.npy")
    by: dict[str, LibraryIndex] = {}
    for lib in dict.fromkeys(c.library for c in chunks):
        idx = [i for i, c in enumerate(chunks) if c.library == lib]
        lc = [chunks[i] for i in idx]
        by[lib] = LibraryIndex(lc, vecs[idx], BM25([tokenize(c.contextual) for c in lc]))
    return Index(meta, by)
