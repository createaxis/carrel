"""Build the index:  snapshot → chunks (with contextual headers) → embeddings → data/index/.

    uv run python -m app.ingest.run                      # rebuild index from the committed snapshot
    uv run python -m app.ingest.run --fetch               # (re)fetch all real libraries politely, then index
    uv run python -m app.ingest.run --fetch --library essex
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time

import numpy as np

from app.config import get_settings
from app.ingest.chunk import Chunk, chunk_page
from app.ingest.demo_library import write_demo_library
from app.ingest.embed import embed_texts
from app.ingest.fetch import fetch_library
from app.ingest.sources import INDEX, SNAPSHOT, libraries


def load_chunks() -> list[Chunk]:
    out: list[Chunk] = []
    for lib in libraries():
        seen: set[str] = set()
        for p in sorted((SNAPSHOT / lib.id).glob("*.json")):
            page = json.loads(p.read_text(encoding="utf-8"))
            key = page["question"].lower().strip()
            if key in seen:  # dedupe repeated questions within a library
                continue
            seen.add(key)
            out += chunk_page(page, lib.short, p.stem, trusted=not page.get("planted_attack", False))
    return out


def build_index() -> dict:
    s = get_settings()
    chunks = load_chunks()
    vecs, embedder, tokens = embed_texts([c.contextual for c in chunks], s.embedding_model)
    INDEX.mkdir(parents=True, exist_ok=True)
    (INDEX / "chunks.jsonl").write_text("\n".join(json.dumps(c.to_dict(), ensure_ascii=False) for c in chunks), encoding="utf-8")
    np.save(INDEX / "vectors.npy", vecs)
    meta = {"embedder": embedder, "dim": int(vecs.shape[1]) if len(vecs) else 0, "chunks": len(chunks),
            "by_library": {lib.id: sum(1 for c in chunks if c.library == lib.id) for lib in libraries()},
            "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "embedding_tokens": tokens}
    (INDEX / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--library")
    a = ap.parse_args()
    write_demo_library()
    if a.fetch:
        for lib in libraries():
            if lib.local or (a.library and lib.id != a.library):
                continue
            print(f"fetching {lib.name} …")
            n = asyncio.run(fetch_library(lib))
            print(f"  {n} pages")
    print(json.dumps(build_index(), indent=1))


if __name__ == "__main__":
    main()
