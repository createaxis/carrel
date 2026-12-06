"""Library source definitions (data/sources.yaml)."""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

DATA = Path(__file__).resolve().parents[2] / "data"
SNAPSHOT = DATA / "snapshot"
INDEX = DATA / "index"


@dataclass(frozen=True)
class Library:
    id: str
    name: str
    short: str
    country: str
    homepage: str
    attribution: str
    max_pages: int = 20
    seeds: tuple[str, ...] = field(default_factory=tuple)
    local: bool = False

    def public(self) -> dict:
        return {"id": self.id, "name": self.name, "short": self.short, "country": self.country,
                "homepage": self.homepage, "attribution": self.attribution, "fictional": self.local}


@lru_cache
def libraries() -> tuple[Library, ...]:
    raw = yaml.safe_load((DATA / "sources.yaml").read_text(encoding="utf-8"))["libraries"]
    return tuple(Library(**{**r, "seeds": tuple(r.get("seeds", []))}) for r in raw)


def library(lib_id: str) -> Library | None:
    return next((x for x in libraries() if x.id == lib_id), None)
