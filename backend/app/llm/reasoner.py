"""All reasoning calls, live or simulated, through the gateway (ledger, budgets, spans).

Each function builds its messages from the agent's harness spec (system prompt), calls the live model with a typed
structured output, or the simulated twin, and returns the same Pydantic type either way.
"""
from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from app.config import get_settings
from app.harness.specs import AGENTS
from app.llm import simulated as sim
from app.llm.gateway import gateway, resolve, resolve_verifier
from app.llm.schemas import Draft, FAQSuggestion, JudgeScore, Route, Verification


def _parsed(out: Any, schema: type) -> Any:
    if isinstance(out, dict):
        if out.get("parsed") is not None:
            return out["parsed"]
        raise ValueError(f"model returned no valid {schema.__name__}: {out.get('parsing_error')}")
    return out


async def _structured(run_id: str, agent: str, purpose: str, model_id: str | None, schema: type, msgs: list[BaseMessage],
                      fake, resolved=None) -> Any:
    r = resolved or resolve(model_id or "")

    async def live() -> Any:
        return await gateway.chat_model(r.model).with_structured_output(schema, include_raw=True).ainvoke(msgs)

    def simulated() -> tuple[Any, str, list]:
        v = fake()
        return v, v.model_dump_json(), []

    return _parsed(await gateway.invoke(run_id=run_id, agent=agent, purpose=purpose, resolved=r, messages=msgs,
                                        live_call=live, simulated_call=simulated), schema)


def models_meta() -> dict[str, Any]:
    s = get_settings()
    w, v, j = resolve(s.writer_model), resolve_verifier(), resolve(s.judge_model)
    return {k: {"model": x.model, "vendor": x.vendor, "live": x.live, "note": x.note}
            for k, x in (("writer", w), ("verifier", v), ("judge", j))}


async def route(run_id: str, question: str, history: list[str]) -> Route:
    spec = AGENTS["router"]
    convo = "\n".join(f"- earlier question: {h}" for h in history[-4:]) or "(no earlier questions)"
    msgs = [SystemMessage(spec.system_prompt()), HumanMessage(f"<conversation>\n{convo}\n</conversation>\n<question>{question}</question>")]
    return await _structured(run_id, "router", "route", get_settings().writer_model, Route, msgs, lambda: sim.route(question, history))


async def draft(run_id: str, question: str, context: str, passages: list[dict], library_name: str, desk: bool = False,
                feedback: str = "") -> Draft:
    spec = AGENTS["desk_drafter" if desk else "writer"]
    extra = f"\n<previous_attempt_problems>{feedback}</previous_attempt_problems>" if feedback else ""
    msgs = [SystemMessage(spec.system_prompt()),
            HumanMessage(f"<library>{library_name}</library>\n<passages>\n{context}\n</passages>\n<question>{question}</question>{extra}")]
    return await _structured(run_id, spec.name, "draft", get_settings().writer_model, Draft, msgs, lambda: sim.draft(question, passages))


async def verify(run_id: str, d: Draft, passages: list[dict]) -> tuple[Verification, str]:
    r = resolve_verifier()
    spec = AGENTS["verifier"]
    by_n = {p["n"]: p for p in passages}
    lines = []
    for i, s in enumerate(d.sentences):
        cited = "\n".join(f"  [{n}] {by_n[n]['text']}" for n in s.citations if n in by_n) or "  (no citation)"
        lines.append(f"Sentence {i}: {s.text}\n Cited passages:\n{cited}")
    msgs = [SystemMessage(spec.system_prompt()), HumanMessage("\n\n".join(lines))]
    v = await _structured(run_id, "verifier", "verify", None, Verification, msgs, lambda: sim.verify(d, passages), resolved=r)
    return v, r.model


async def judge(run_id: str, question: str, answer: str, rubric: str, must_include: list[str], outcome_ok: bool) -> JudgeScore:
    spec = AGENTS["judge"]
    msgs = [SystemMessage(spec.system_prompt()),
            HumanMessage(f"<question>{question}</question>\n<rubric>{rubric}</rubric>\n<expected_facts>{json.dumps(must_include)}"
                         f"</expected_facts>\n<outcome_as_expected>{outcome_ok}</outcome_as_expected>\n<answer>{answer[:4000]}</answer>")]
    return await _structured(run_id, "judge", "judge", get_settings().judge_model, JudgeScore, msgs,
                             lambda: sim.judge(answer, must_include, outcome_ok))


async def suggest_faq(run_id: str, questions: list[str], library_name: str) -> FAQSuggestion:
    spec = AGENTS["gap_writer"]
    msgs = [SystemMessage(spec.system_prompt()),
            HumanMessage(f"<library>{library_name}</library>\n<unanswered_questions>\n" + "\n".join(f"- {q}" for q in questions) +
                         "\n</unanswered_questions>")]
    return await _structured(run_id, "gap_writer", "suggest_faq", get_settings().writer_model, FAQSuggestion, msgs,
                             lambda: sim.suggest_faq(questions, library_name))
