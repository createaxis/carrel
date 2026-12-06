"""Question and event persistence (SQLAlchemy 2 async). SQLite locally; Postgres in production via DATABASE_URL.

Only *redacted* question text is ever stored.
"""
from __future__ import annotations

import json
import time
from typing import Any

from sqlalchemy import JSON, Float, Integer, String, Text, func, select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class QuestionRow(Base):
    __tablename__ = "questions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    question: Mapped[str] = mapped_column(Text)            # redacted
    library: Mapped[str] = mapped_column(String(32), index=True)
    channel: Mapped[str] = mapped_column(String(16), index=True)   # patron | desk | eval
    thread_id: Mapped[str] = mapped_column(String(40), index=True, default="")
    parent_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    principal: Mapped[str] = mapped_column(String(64))
    role: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(24), index=True)
    outcome: Mapped[str | None] = mapped_column(String(24), nullable=True, index=True)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)
    updated_at: Mapped[float] = mapped_column(Float, default=time.time)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class EventRow(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(32), index=True)
    seq: Mapped[int] = mapped_column(Integer)
    type: Mapped[str] = mapped_column(String(32))
    data: Mapped[str] = mapped_column(Text)


class Repo:
    def __init__(self, url: str) -> None:
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        self.engine: AsyncEngine = create_async_engine(url, pool_pre_ping=True)
        self.session = async_sessionmaker(self.engine, expire_on_commit=False)

    async def init(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def create(self, qid: str, question: str, library: str, channel: str, thread_id: str, parent_id: str | None,
                     principal: str, role: str) -> None:
        async with self.session() as s, s.begin():
            s.add(QuestionRow(id=qid, question=question, library=library, channel=channel, thread_id=thread_id, parent_id=parent_id,
                              principal=principal, role=role, status="queued", summary={}))

    async def update(self, qid: str, **fields: Any) -> None:
        async with self.session() as s, s.begin():
            row = await s.get(QuestionRow, qid)
            if row:
                for k, v in fields.items():
                    setattr(row, k, v)
                row.updated_at = time.time()

    async def get(self, qid: str) -> dict[str, Any] | None:
        async with self.session() as s:
            row = await s.get(QuestionRow, qid)
            return _dict(row) if row else None

    async def list(self, limit: int = 50, channel: str | None = None, status: str | None = None, outcome: str | None = None,
                   library: str | None = None) -> list[dict[str, Any]]:
        q = select(QuestionRow)
        if channel:
            q = q.where(QuestionRow.channel == channel)
        if status:
            q = q.where(QuestionRow.status == status)
        if outcome:
            q = q.where(QuestionRow.outcome == outcome)
        if library:
            q = q.where(QuestionRow.library == library)
        async with self.session() as s:
            rows = (await s.execute(q.order_by(QuestionRow.created_at.desc()).limit(limit))).scalars()
            return [_dict(r) for r in rows]

    async def thread_history(self, thread_id: str, before: float, limit: int = 4) -> list[str]:
        if not thread_id:
            return []
        async with self.session() as s:
            rows = (await s.execute(select(QuestionRow.question).where(QuestionRow.thread_id == thread_id, QuestionRow.created_at < before,
                                                                       QuestionRow.channel == "patron")
                                    .order_by(QuestionRow.created_at.desc()).limit(limit))).scalars()
            return list(reversed(list(rows)))

    async def spend_since(self, since: float) -> float:
        async with self.session() as s:
            rows = (await s.execute(select(QuestionRow.summary).where(QuestionRow.created_at >= since))).scalars()
            return round(sum(float((r or {}).get("cost_usd") or 0) for r in rows), 6)

    async def add_events(self, batch: list[tuple[str, int, dict[str, Any]]]) -> None:
        """One transaction per batch: a single ordered writer keeps SQLite free of lock contention."""
        async with self.session() as s, s.begin():
            s.add_all([EventRow(run_id=r, seq=q, type=str(e.get("type")), data=json.dumps(e, default=str)) for r, q, e in batch])

    async def max_seq(self, qid: str) -> int:
        async with self.session() as s:
            return (await s.execute(select(func.max(EventRow.seq)).where(EventRow.run_id == qid))).scalar() or 0

    async def events(self, qid: str, after: int = -1) -> list[dict[str, Any]]:
        async with self.session() as s:
            rows = (await s.execute(select(EventRow).where(EventRow.run_id == qid, EventRow.seq > after).order_by(EventRow.seq))).scalars()
            return [json.loads(r.data) for r in rows]

    async def stats(self) -> dict[str, Any]:
        async with self.session() as s:
            rows = (await s.execute(select(QuestionRow.channel, QuestionRow.outcome, func.count())
                                    .group_by(QuestionRow.channel, QuestionRow.outcome))).all()
            return {f"{c}:{o}": n for c, o, n in rows}


def _dict(r: QuestionRow) -> dict[str, Any]:
    return {"id": r.id, "question": r.question, "library": r.library, "channel": r.channel, "thread_id": r.thread_id,
            "parent_id": r.parent_id, "status": r.status, "outcome": r.outcome, "created_at": r.created_at,
            "updated_at": r.updated_at, "answer": r.answer, "summary": r.summary or {}}
