"""Hybrid retrieval (Context Engineering): BM25 + vector similarity, fused with reciprocal rank fusion, per-page cap.

Also computes *retrieval strength*: how well the best passage actually matches the question. RRF only ranks, so
strength uses absolute signals (cosine similarity and keyword coverage) and drives the "I don't know" decision.
"""
from __future__ import annotations

import math
import os
import time
import uuid
from collections import Counter
from dataclasses import dataclass

import numpy as np

from app.config import get_settings
from app.ingest.chunk import Chunk
from app.ingest.embed import _hash_vec, embed_texts
from app.llm.gateway import ModelCall, ledger
from app.llm.pricing import cost
from app.observability.tracing import span
from app.retrieval.index import load_index, tokenize

RRF_K = 60


@dataclass
class Hit:
    chunk: Chunk
    fused: float
    bm25: float
    cosine: float
    matched: tuple[str, ...]
    coverage: float  # share of the question's content words found in this passage

    def as_dict(self) -> dict:
        return {"chunk_id": self.chunk.id, "url": self.chunk.url, "question": self.chunk.question, "topic": self.chunk.topic,
                "fused": round(self.fused, 4), "bm25": round(self.bm25, 3), "cosine": round(self.cosine, 3),
                "matched": list(self.matched), "coverage": round(self.coverage, 2), "trusted": self.chunk.trusted}


@dataclass
class Retrieval:
    hits: list[Hit]
    strength: float      # 0..1
    mode: str            # "hybrid" | "keyword-only"
    query: str


def _query_vector(query: str, run_id: str | None) -> np.ndarray | None:
    idx = load_index()
    if idx.embedder == "hashing-768":
        return _hash_vec(query)
    if not os.getenv("OPENAI_API_KEY"):  # index built with OpenAI embeddings but no key now: keyword-only
        return None
    t0 = time.perf_counter()
    vecs, name, tokens = embed_texts([query], get_settings().embedding_model)
    if run_id:  # embeddings are model calls too: they land on the ledger with their (tiny) cost
        ledger.add(ModelCall(uuid.uuid4().hex[:10], run_id, "retriever", "embed", name, "openai", True, tokens, 0,
                             cost(name, tokens, 0), round((time.perf_counter() - t0) * 1000, 1),
                             [{"role": "human", "content": query}], f"{vecs.shape[1]}-d vector"))
    return vecs[0]


def search(query: str, library: str, k: int | None = None, run_id: str | None = None, exclude: set[str] | None = None) -> Retrieval:
    k = k or get_settings().retrieve_k
    li = load_index().by_library.get(library)
    if not li:
        return Retrieval([], 0.0, "none", query)
    with span("retrieval.search", kind="tool", **{"carrel.library": library}):
        q_tokens = tokenize(query)
        bm = li.bm25.scores(q_tokens)
        qv = _query_vector(query, run_id)
        cos = (li.vectors @ qv) if qv is not None and len(li.vectors) else np.zeros(len(li.chunks))
        bm_rank = {i: r for r, i in enumerate(sorted(range(len(bm)), key=lambda i: -bm[i][0])) if bm[i][0] > 0}
        cos_rank = {i: r for r, i in enumerate(sorted(range(len(cos)), key=lambda i: -cos[i]))} if qv is not None else {}
        fused = {i: (1 / (RRF_K + bm_rank[i] + 1) if i in bm_rank else 0) + (1 / (RRF_K + cos_rank[i] + 1) if i in cos_rank else 0)
                 for i in range(len(li.chunks))}
        order = sorted(fused, key=lambda i: -fused[i])
        hits: list[Hit] = []
        per_page: Counter[str] = Counter()
        # idf-weighted coverage: a question word that appears in *no* page (e.g. "dog") counts most, so a passage that
        # only matches common words ("bring", "borrow") is weak evidence. This is what makes "I don't know" reliable.
        n_docs = len(li.chunks)
        unseen = 2 * math.log(1 + (n_docs + 0.5) / 0.5)  # a word on no page at all is likely the real topic
        q_set = set(q_tokens)
        q_weight = sum(li.bm25.idf.get(t, unseen) for t in q_set) or 1.0
        for i in order:
            c = li.chunks[i]
            if fused[i] <= 0 or (exclude and c.id in exclude) or per_page[c.url] >= 2:
                continue
            per_page[c.url] += 1
            cov = sum(li.bm25.idf.get(t, unseen) for t in set(bm[i][1])) / q_weight
            hits.append(Hit(c, fused[i], bm[i][0], float(cos[i]), bm[i][1], cov))
            if len(hits) == k:
                break
    strength = 0.0
    if hits:
        top_cos = max(h.cosine for h in hits[:3])
        top_cov = max(h.coverage for h in hits[:3])
        if load_index().embedder == "hashing-768" or qv is None:
            strength = top_cov                                   # keyword coverage only
        else:                                                    # cosine on text-embedding-3-small: ~0.25 unrelated, ~0.55+ on-topic
            strength = max(min(1.0, max(0.0, (top_cos - 0.25) / 0.35)), top_cov * 0.9)
    return Retrieval(hits, round(strength, 3), "hybrid" if qv is not None else "keyword-only", query)
