"""Embeddings: OpenAI text-embedding-3-small when a key is set; a deterministic hashing embedder otherwise.

The hashing embedder keeps keyless mode (tests, CI, offline demos) fully working. It's weaker at meaning, and the UI
says so. Called over plain HTTPS (no SDK) so ingestion stays light.
"""
from __future__ import annotations

import hashlib
import os
import re

import httpx
import numpy as np

HASH_DIM = 768
_TOK = re.compile(r"[a-z0-9]+")


def _hash_vec(text: str) -> np.ndarray:
    toks = _TOK.findall(text.lower())
    feats = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:], strict=False)]
    v = np.zeros(HASH_DIM, dtype=np.float32)
    for f in feats:
        h = int.from_bytes(hashlib.blake2b(f.encode(), digest_size=8).digest(), "little")
        v[h % HASH_DIM] += 1.0 if (h >> 63) & 1 else -1.0
    n = np.linalg.norm(v)
    return v / n if n else v


def embedder_name(model: str) -> str:
    """Which embedder will actually run for this configured model id."""
    return model if (model.startswith("openai:") and os.getenv("OPENAI_API_KEY")) else "hashing-768"


def embed_texts(texts: list[str], model: str) -> tuple[np.ndarray, str, int]:
    """Returns (unit vectors, embedder name, tokens used)."""
    name = embedder_name(model)
    if name == "hashing-768":
        return np.stack([_hash_vec(t) for t in texts]) if texts else np.zeros((0, HASH_DIM), np.float32), name, 0
    vecs, tokens = [], 0
    with httpx.Client(timeout=60) as c:
        for i in range(0, len(texts), 96):
            r = c.post("https://api.openai.com/v1/embeddings",
                       headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                       json={"model": model.split(":", 1)[1], "input": texts[i:i + 96]})
            r.raise_for_status()
            body = r.json()
            vecs += [d["embedding"] for d in sorted(body["data"], key=lambda d: d["index"])]
            tokens += body.get("usage", {}).get("total_tokens", 0)
    arr = np.asarray(vecs, dtype=np.float32)
    arr /= np.linalg.norm(arr, axis=1, keepdims=True) + 1e-12
    return arr, name, tokens
