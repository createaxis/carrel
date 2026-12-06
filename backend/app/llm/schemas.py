"""Typed outputs for every agent (Harness: output contracts). Live models fill these via structured output; the
simulated reasoner returns the same types, so the pipeline can't tell the difference."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Route(BaseModel):
    """Router (Orchestration): pick the path, and write a standalone search query (resolving follow-ups from memory)."""
    route: Literal["answer", "handoff", "out_of_scope"] = Field(
        description="answer: general library question the pages may cover. handoff: about the person's own account, "
                    "loans, fines or records. out_of_scope: unrelated to the library.")
    reason: str = Field(description="one short sentence")
    search_query: str = Field(description="standalone search query; resolve pronouns and follow-ups using the conversation")
    alt_query: str = Field(description="a differently-worded query with synonyms, used if the first search isn't enough")


class Sentence(BaseModel):
    text: str = Field(description="one sentence of the answer, plain English, no citation markers inside")
    citations: list[int] = Field(default_factory=list, description="numbers of the passages that support this sentence")


class Draft(BaseModel):
    """Writer output: sentence-level so every claim's citation can be checked."""
    answerable: bool = Field(description="false if the passages don't contain the answer")
    sentences: list[Sentence] = Field(default_factory=list, max_length=8)
    format: Literal["paragraph", "list"] = "paragraph"
    note: str = Field(default="", description="for staff: anything uncertain or worth checking")

    def render(self) -> str:
        parts = [f"{s.text.strip()}" + "".join(f" [{n}]" for n in s.citations) for s in self.sentences]
        return "\n".join(f"- {p}" for p in parts) if self.format == "list" else " ".join(parts)


class Verdict(BaseModel):
    index: int = Field(description="0-based sentence index")
    verdict: Literal["supported", "partly", "unsupported"]
    note: str = Field(description="one short sentence: why")


class Verification(BaseModel):
    """Verifier output: a second vendor checks each sentence against the passages it cites."""
    verdicts: list[Verdict]
    summary: str = Field(description="one sentence overall")


class JudgeScore(BaseModel):
    score: float = Field(ge=0, le=1)
    reasoning: str


class FAQSuggestion(BaseModel):
    """Gap writer: a suggested FAQ entry for librarians to verify and publish themselves."""
    title: str = Field(description="the question, as a patron would ask it")
    draft_answer: str = Field(description="a draft answer with placeholders like [check: loan period] where facts are unknown")
    why: str = Field(description="one sentence: what patrons asked that the pages don't cover")
