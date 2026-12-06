"""API tests: the full flows a patron, a librarian and a manager go through (simulated mode)."""
from __future__ import annotations

import asyncio
import json

import httpx
import pytest
from asgi_lifespan import LifespanManager

from app.main import app

OP = {"X-API-Key": "demo-operator"}


@pytest.fixture
async def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CARREL_DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path.as_posix()}/t.db")
    from app.config import get_settings
    get_settings.cache_clear()
    async with LifespanManager(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
            yield c
    get_settings.cache_clear()


async def wait(c, qid, want, seconds=30):
    for _ in range(seconds * 10):
        r = (await c.get(f"/api/v1/ask/{qid}")).json()
        if r["status"] in want:
            return r
        await asyncio.sleep(0.1)
    raise AssertionError(f"stuck in {r['status']}")


async def ask(c, q, lib, **kw):
    r = await c.post("/api/v1/ask", json={"question": q, "library": lib, **kw}, headers=OP)
    assert r.status_code == 200, r.text
    return r.json()["question_id"]


async def test_meta_and_health(client):
    assert (await client.get("/healthz")).json() == {"status": "ok"}
    m = (await client.get("/api/v1/meta")).json()
    assert m["mode"] == "simulated" and {lib["id"] for lib in m["libraries"]} >= {"essex", "american", "iit", "demo"}
    assert {a["name"] for a in m["agents"]} >= {"router", "writer", "verifier", "desk_drafter"}
    assert "carrel_outcomes_total" in (await client.get("/metrics")).text


async def test_rbac(client):
    assert (await client.post("/api/v1/ask", json={"question": "hours?", "library": "demo"})).status_code == 403
    assert (await client.put("/api/v1/policies", json=[], headers=OP)).status_code == 403


async def test_ask_streams_a_cited_answer_and_replays(client):
    qid = await ask(client, "How long can I borrow a laptop?", "american")
    row = await wait(client, qid, {"done", "failed"})
    assert row["outcome"] == "answer" and "one week" in row["answer"] and row["summary"]["citations"]
    async with client.stream("GET", f"/api/v1/ask/{qid}/events") as r:
        types = [json.loads(line[5:])["type"] async for line in r.aiter_lines() if line.startswith("data:")]
    assert types[0] == "run_start" and {"retrieval", "draft", "verify", "answer"} <= set(types)
    assert (await client.get(f"/api/v1/ask/{qid}/calls")).json()["totals"]["calls"] >= 3
    assert any(s["kind"] == "llm" for s in (await client.get(f"/api/v1/ask/{qid}/trace")).json())


async def test_stored_question_is_redacted(client):
    qid = await ask(client, "I'm Jane Doe, card 2900 1234 5678. How do I renew books?", "demo")
    row = await wait(client, qid, {"done", "failed"})
    assert "Jane" not in row["question"] and "2900" not in row["question"]


async def test_handoff_desk_approve_then_memory_reuse(client):
    qid = await ask(client, "Can I bring my dog?", "essex")
    assert (await wait(client, qid, {"done"}))["outcome"] == "abstain"
    desk_id = (await client.post("/api/v1/handoff", json={"question_id": qid}, headers=OP)).json()["desk_id"]
    row = await wait(client, desk_id, {"needs_review"})
    assert row["channel"] == "desk"
    reply = "Only assistance animals are allowed inside the library."
    r = await client.post(f"/api/v1/desk/{desk_id}/decision", json={"action": "approve", "reply": reply}, headers=OP)
    assert r.status_code == 200
    row = await wait(client, desk_id, {"done"})
    assert row["summary"]["decision"]["action"] == "approve" and row["summary"]["decision"]["sent"]
    assert any(m["reply"] == reply for m in (await client.get("/api/v1/memory")).json())
    assert any(s["reply"] == reply for s in (await client.get("/api/v1/desk/sent")).json())
    # long-term memory: the approved reply now answers the same question for the next patron, with a citation
    qid2 = await ask(client, "Can I bring my dog into the library?", "essex")
    row2 = await wait(client, qid2, {"done"})
    assert row2["outcome"] == "answer" and "assistance animals" in row2["answer"]


async def test_desk_discard_sends_nothing(client):
    qid = await ask(client, "Is there a cafe inside the library?", "american")
    await wait(client, qid, {"done"})
    desk_id = (await client.post("/api/v1/handoff", json={"question_id": qid}, headers=OP)).json()["desk_id"]
    await wait(client, desk_id, {"needs_review"})
    await client.post(f"/api/v1/desk/{desk_id}/decision", json={"action": "discard"}, headers=OP)
    row = await wait(client, desk_id, {"done"})
    assert row["summary"]["decision"]["action"] == "discard" and "sent" not in row["summary"]["decision"]
    assert (await client.post(f"/api/v1/desk/{desk_id}/decision", json={"action": "approve"}, headers=OP)).status_code == 409


async def test_content_gap_suggestion_needs_librarian_approval(client):
    for q in ("Can I rent a locker?", "Are there lockers for students?"):
        await wait(client, await ask(client, q, "iit"), {"done"})
    clusters = (await client.get("/api/v1/gaps")).json()["clusters"]
    assert clusters
    c = clusters[0]
    sug = (await client.post("/api/v1/gaps/suggest", json={"cluster_key": c["cluster_key"], "library": c["library"],
                                                           "questions": c["questions"]}, headers=OP)).json()
    assert sug["status"] == "staged" and sug["policy"]["decision"] == "ask"
    pub = (await client.post(f"/api/v1/gaps/{sug['id']}/decision", json={"action": "approve"}, headers=OP)).json()
    assert pub["status"] == "published" and (await client.get("/api/v1/gaps")).json()["published"]


async def test_follow_up_uses_conversation_memory(client):
    first = await ask(client, "How long can I borrow a laptop?", "iit", thread_id="th1")
    await wait(client, first, {"done"})
    nxt = await ask(client, "can I renew it?", "iit", thread_id="th1")
    row = await wait(client, nxt, {"done"})
    assert row["outcome"] == "answer" and "renew" in row["answer"].lower()


async def test_daily_budget_refuses_new_questions(client, monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "daily_cost_budget_usd", 0.0)
    r = await client.post("/api/v1/ask", json={"question": "hours?", "library": "demo"}, headers=OP)
    assert r.status_code == 429 and "budget" in r.json()["detail"]


def test_prod_never_trusts_placeholder_admin_keys():
    from app.config import Settings
    s = Settings(env="prod", api_keys="dev-admin:admin,demo-operator:operator," + "k" * 32 + ":admin")
    assert s.key_roles == {"demo-operator": "operator", "k" * 32: "admin"}
