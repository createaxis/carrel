"""Question manager: runs the pipeline as background tasks, fans events out to subscribers, persists them in order,
and resumes desk questions after a librarian decides. The event bus is in-process (one node); swap `Bus` for Redis
Streams/NATS to run many replicas: pipeline state already lives in the checkpointer, not in memory.

Privacy: questions are redacted *before* anything is stored or sent to a model.
"""
from __future__ import annotations

import asyncio
import time
import uuid
from collections import defaultdict
from collections.abc import AsyncIterator
from typing import Any

from langgraph.types import Command

from app.config import get_settings
from app.llm.gateway import ledger
from app.observability.logging import log
from app.observability.metrics import ACTIVE_RUNS, RUNS
from app.observability.tracing import current_run_id, recorder, span
from app.runtime.store import Repo
from app.security.privacy import redact_patron

TERMINAL = {"done", "failed", "cancelled"}


class Bus:
    def __init__(self) -> None:
        self.subs: dict[str, set[asyncio.Queue[dict[str, Any] | None]]] = defaultdict(set)

    def publish(self, qid: str, event: dict[str, Any]) -> None:
        for q in list(self.subs.get(qid, ())):
            q.put_nowait(event)

    def subscribe(self, qid: str) -> asyncio.Queue[dict[str, Any] | None]:
        q: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue(maxsize=10_000)
        self.subs[qid].add(q)
        return q

    def unsubscribe(self, qid: str, q: asyncio.Queue) -> None:
        self.subs[qid].discard(q)


class RunManager:
    def __init__(self, graph: Any, repo: Repo) -> None:
        self.graph = graph
        self.repo = repo
        self.bus = Bus()
        self.seq: dict[str, int] = defaultdict(int)
        self.tasks: dict[str, asyncio.Task] = {}
        self.timeouts: dict[str, asyncio.Task] = {}
        # Events are persisted by ONE writer task, in publish order and in batches.
        self._writes: asyncio.Queue[tuple[str, int, dict[str, Any]]] = asyncio.Queue()
        self._writer: asyncio.Task | None = None
        recorder.listeners.append(self._on_span)

    # ---------------------------------------------------------------- events
    def _on_span(self, qid: str, s: dict[str, Any]) -> None:
        if s["kind"] in ("node", "tool", "llm"):
            self._publish(qid, {"type": "span", "span": s})

    def _publish(self, qid: str, event: dict[str, Any], persist: bool = True) -> None:
        event.setdefault("ts", time.time())
        if persist:
            self.seq[qid] += 1
            event["seq"] = self.seq[qid]
            self._writes.put_nowait((qid, event["seq"], event))
            if self._writer is None or self._writer.done():
                self._writer = asyncio.get_running_loop().create_task(self._write_loop())
        self.bus.publish(qid, event)

    async def _write_loop(self) -> None:
        while True:
            batch = [await self._writes.get()]
            while not self._writes.empty() and len(batch) < 500:
                batch.append(self._writes.get_nowait())
            for attempt in range(3):
                try:
                    await self.repo.add_events(batch)
                    break
                except Exception as exc:  # keep the writer alive; a lost batch is logged, never silent
                    if attempt == 2:
                        log.error("event_write_failed", events=len(batch), error=str(exc))
                    await asyncio.sleep(0.2 * (attempt + 1))
            for _ in batch:
                self._writes.task_done()

    async def flush(self) -> None:
        if self._writer and not self._writer.done():
            await self._writes.join()

    async def subscribe(self, qid: str, after: int = -1) -> AsyncIterator[dict[str, Any]]:
        q = self.bus.subscribe(qid)
        await self.flush()
        try:
            last = after
            for e in await self.repo.events(qid, after):  # replay history, then go live
                last = e.get("seq", last)
                yield e
            row = await self.repo.get(qid)
            if row and row["status"] in TERMINAL | {"needs_review"} and qid not in self.tasks:
                yield {"type": "run_end", "status": row["status"]}
                return
            while True:
                e = await q.get()
                if e is None:
                    return
                if e.get("seq") is not None and e["seq"] <= last:
                    continue
                yield e
                if e["type"] in ("run_end", "paused"):
                    return
        finally:
            self.bus.unsubscribe(qid, q)

    # ---------------------------------------------------------------- lifecycle
    async def admit(self) -> str | None:
        s = get_settings()
        active = sum(1 for t in self.tasks.values() if not t.done())
        if active >= s.max_active:
            return f"{active} questions already being answered (limit {s.max_active}); try again in a moment"
        spent = await self.repo.spend_since(time.time() - 86_400)
        if spent >= s.daily_cost_budget_usd:
            return f"The demo's daily budget is used up (${spent:.2f} of ${s.daily_cost_budget_usd:.2f}). Try again tomorrow."
        return None

    async def start(self, question: str, library: str, principal: str, role: str, channel: str = "patron",
                    thread_id: str = "", parent_id: str | None = None) -> str:
        qid = "q_" + uuid.uuid4().hex[:12]
        clean, findings = redact_patron(question)        # redact before ANY storage or model call
        now = time.time()
        history = await self.repo.thread_history(thread_id, now) if channel == "patron" else []
        await self.repo.create(qid, clean, library, channel, thread_id, parent_id, principal, role)
        inp = {"question_id": qid, "question": clean, "library": library, "channel": channel, "principal": principal,
               "role": role, "history": history, "parent_id": parent_id,
               "findings": [f.__dict__ for f in findings]}
        self.tasks[qid] = asyncio.create_task(self._execute(qid, inp))
        return qid

    async def resume(self, qid: str, action: str, reply: str | None, by: str) -> None:
        row = await self.repo.get(qid)
        if not row or row["status"] != "needs_review":
            raise ValueError("this draft is not waiting for a decision")
        if qid not in self.seq:
            self.seq[qid] = await self.repo.max_seq(qid)
        if t := self.timeouts.pop(qid, None):
            t.cancel()
        self._publish(qid, {"type": "review_decision", "action": action, "by": by})
        self.tasks[qid] = asyncio.create_task(self._execute(qid, Command(resume={"action": action, "reply": reply, "by": by})))

    async def _ask_timeout(self, qid: str, seconds: int) -> None:
        await asyncio.sleep(seconds)
        self.timeouts.pop(qid, None)
        log.warning("ask_timeout", question_id=qid)
        await self.resume(qid, "discard", None, by="policy:ask-timeout")

    async def _execute(self, qid: str, inp: Any) -> None:
        cfg = {"configurable": {"thread_id": qid}, "recursion_limit": 40}
        token = current_run_id.set(qid)
        ACTIVE_RUNS.inc()
        status = "running"
        await self.repo.update(qid, status="running")
        self._publish(qid, {"type": "run_start" if isinstance(inp, dict) else "run_resume"})
        try:
            with span("question", kind="run", **{"carrel.resumed": not isinstance(inp, dict)}):
                async for mode, chunk in self.graph.astream(inp, cfg, stream_mode=["updates", "custom"]):
                    if mode == "custom":
                        self._publish(qid, chunk, persist=chunk.get("type") != "token")
                    elif "__interrupt__" in chunk:
                        status = "needs_review"
                        self._publish(qid, {**chunk["__interrupt__"][0].value, "type": "review_required"})
            values = (await self.graph.aget_state(cfg)).values
            if status != "needs_review":
                status = "done"
            ver = values.get("verification") or {}
            summary = {**ledger.totals(qid), "outcome": values.get("outcome"), "confidence": values.get("confidence"),
                       "attempts": values.get("attempt", 0), "strength": (values.get("retrieval") or {}).get("strength"),
                       "supported": sum(1 for v in ver.get("verdicts", []) if v["verdict"] == "supported"),
                       "sentences": len(ver.get("verdicts", [])), "citations": values.get("citations", []),
                       "decision": values.get("decision"), "verifier": ver.get("model")}
            await self.repo.update(qid, status=status, outcome=values.get("outcome"), answer=values.get("answer"), summary=summary)
            if status == "needs_review":
                self.timeouts[qid] = asyncio.create_task(self._ask_timeout(qid, get_settings().ask_timeout_s))
                self._publish(qid, {"type": "paused", "summary": summary})
            else:
                RUNS.labels(status).inc()
                self._publish(qid, {"type": "run_end", "status": status, "summary": summary})
        except asyncio.CancelledError:
            await self.repo.update(qid, status="cancelled")
            RUNS.labels("cancelled").inc()
            self._publish(qid, {"type": "run_end", "status": "cancelled"})
        except Exception as exc:  # noqa: BLE001
            log.exception("question_failed", question_id=qid)
            await self.repo.update(qid, status="failed", answer=f"Something went wrong: {type(exc).__name__}")
            RUNS.labels("failed").inc()
            self._publish(qid, {"type": "run_end", "status": "failed", "error": f"{type(exc).__name__}: {exc}"})
        finally:
            ACTIVE_RUNS.dec()
            current_run_id.reset(token)
            self.tasks.pop(qid, None)
