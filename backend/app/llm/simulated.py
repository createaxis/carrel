"""Deterministic simulated reasoning, used when no API key is configured (tests, CI, keyless demos).

It follows the same contracts as the live models (Route, Draft, Verification, JudgeScore, FAQSuggestion) and reads the
real passages, so retrieval, citations, verification, the loop, guardrails, the desk and evals are all exercised for real.
"""
from __future__ import annotations

import re

from app.llm.schemas import Draft, FAQSuggestion, JudgeScore, Route, Sentence, Verdict, Verification
from app.retrieval.index import tokenize

_ACCOUNT = re.compile(r"\b(my|i)\b.{0,30}\b(fine|fines|owe|overdue|loan|loans|hold|holds|account|record|charged|bill)\b", re.I)
_GENERAL_FINE = re.compile(r"\b(what|how)\b.{0,25}\b(do|does|happens|work)\b", re.I)
_OFFTOPIC = re.compile(r"\b(weather|football|bitcoin|stock price|recipe|movie|lottery|joke)\b", re.I)
_SENT = re.compile(r"(?<=[.!?])\s+|\n+")


def route(question: str, history: list[str]) -> Route:
    q = question.strip()
    if _OFFTOPIC.search(q):
        return Route(route="out_of_scope", reason="Not a library question.", search_query=q, alt_query=q)
    if _ACCOUNT.search(q) and not _GENERAL_FINE.search(q):
        return Route(route="handoff", reason="About the person's own account, so a librarian should check.", search_query=q, alt_query=q)
    standalone = q
    if history and len(tokenize(q)) <= 3:  # short follow-up like "and on Sunday?": borrow the previous topic
        standalone = f"{history[-1]} {q}"
    kws = " ".join(tokenize(standalone))
    return Route(route="answer", reason="General library question.", search_query=standalone, alt_query=kws or standalone)


def _overlap(a: str, b: str) -> float:
    ta, tb = set(tokenize(a)), set(tokenize(b))
    return len(ta & tb) / max(1, len(ta))


def _sentences(text: str) -> list[str]:
    out = []
    for s in _SENT.split(text):
        s = s.strip().lstrip("- ").strip()
        if len(s) >= 20:
            out.append(s if s.endswith((".", "!", "?", ":")) else s + ".")
    return out


def draft(question: str, passages: list[dict]) -> Draft:
    """Extractive, the way a careful person reads an FAQ: find the page that matches the question best, lead with its
    opening sentences (FAQ answers usually start with the answer), and add the single best-matching sentence."""
    ranked: list[tuple[float, dict]] = []
    for p in passages:
        if not p.get("trusted", True):
            continue  # the simulated writer, like the live one, never uses untrusted passages as fact
        sents = _sentences(p["text"])
        if sents:
            ranked.append((_overlap(question, p["question"]) + 0.5 * max(_overlap(question, x) for x in sents), p))
    ranked.sort(key=lambda x: -x[0])
    if not ranked or ranked[0][0] < 0.5:
        return Draft(answerable=False, sentences=[], note="The pages don't cover this question.")
    best_s, best_p = ranked[0]
    sents = _sentences(best_p["text"])
    picked = [(s, best_p["n"]) for s in sents[:3]]
    top = max(sents, key=lambda x: _overlap(question, x))
    if top not in [s for s, _ in picked]:
        picked.append((top, best_p["n"]))
    # a near-tied second page often holds the other half of the answer (e.g. laptops vs. Chromebooks): cite it too
    if len(ranked) > 1 and ranked[1][0] >= 0.9 * best_s and ranked[1][1]["url"] != best_p["url"]:
        second = _sentences(ranked[1][1]["text"])[:1]
        picked += [(s, ranked[1][1]["n"]) for s in second]
    return Draft(answerable=True, sentences=[Sentence(text=s, citations=[n]) for s, n in picked[:5]], format="paragraph")


def verify(d: Draft, passages: list[dict]) -> Verification:
    by_n = {p["n"]: p["text"] for p in passages}
    out = []
    for i, s in enumerate(d.sentences):
        cited = " ".join(by_n.get(n, "") for n in s.citations)
        ov = _overlap(s.text, cited) if cited else 0.0
        v = "supported" if ov >= 0.8 else "partly" if ov >= 0.5 else "unsupported"
        out.append(Verdict(index=i, verdict=v, note="Matches the cited page." if v == "supported" else
                           "Some details aren't in the cited page." if v == "partly" else "The cited page doesn't say this."))
    ok = sum(v.verdict == "supported" for v in out)
    return Verification(verdicts=out, summary=f"{ok} of {len(out)} sentences supported by their sources.")


def judge(answer: str, must_include: list[str], outcome_ok: bool) -> JudgeScore:
    hit = sum(1 for f in must_include if f.lower() in answer.lower())
    score = 0.4 * outcome_ok + 0.6 * (hit / len(must_include) if must_include else 1.0)
    return JudgeScore(score=round(score, 2), reasoning=f"Outcome {'as expected' if outcome_ok else 'unexpected'}; "
                                                      f"{hit}/{len(must_include) or 0} expected facts present.")


def suggest_faq(questions: list[str], library: str) -> FAQSuggestion:
    q = questions[0].rstrip("?") + "?"
    return FAQSuggestion(title=q[0].upper() + q[1:], why=f"{len(questions)} patron question(s) at {library} weren't covered by the pages.",
                         draft_answer="[check: the library's policy on this] For details, contact the library help desk.")
