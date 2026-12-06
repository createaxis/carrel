# Carrel

**Ask the library a question. Get the answer from the library's own pages, with the page linked. If the pages don't say, Carrel tells you, and offers a librarian.**

Made by CreateAxis Solutions.

**Try it live:** [carrel-iota.vercel.app](https://carrel-iota.vercel.app) · API docs: [backend on Railway](https://backend-production-7f4c7fa4.up.railway.app/docs) · One-page overview: [`docs/what-we-are-building.html`](docs/what-we-are-building.html)

> The live demo uses real AI models (Claude Sonnet 5.5 writes, GPT-5.5 checks). Each answer has a spending cap and the demo has a daily cap; if you see "budget used up", try again tomorrow, or run it yourself for free in demo mode.

**Measured with real AI:** 36 of 37 test questions passed (97%), with 100% on privacy and attack cases, at about $0.025 per answer. See the Quality page.

---

## What it does, in one minute

Libraries already publish the answers to most questions: opening hours, how to renew, laptop loans, printing, room booking. But patrons ask at midnight, the help desk is closed, and the right page is three clicks deep.

Carrel reads a library's public help pages and answers questions from them:

- **Every answer shows its sources.** Numbered links open the exact page it came from.
- **It knows when it doesn't know.** If the pages don't cover something, it says so plainly and offers to pass the question to a librarian. It never makes up a policy.
- **A second AI checks every answer.** Claude writes it; GPT-5.5, from a different company, checks each sentence against the sources before you see it.
- **Librarians stay in charge.** Carrel drafts replies for staff with sources attached; nothing is sent until a librarian approves it.
- **Unanswered questions become content ideas.** Carrel groups the questions the pages couldn't answer and suggests new FAQ entries for staff to write.
- **Private details stay private.** Names, emails, phone numbers and library card numbers are removed before anything reaches an AI or a log.

## The screens

| Screen | For | What you can do |
|---|---|---|
| **Ask** | patrons | Pick a library, ask anything, watch the answer stream in with sources and a "how sure is this?" signal |
| **Desk** | librarians | Review drafted replies, then approve, edit or discard; see content gaps |
| **Quality** | managers | See how accurate it is on a fixed test set, and what each answer costs |
| **Under the hood** | engineers | Follow one answer step by step, see every AI call with its cost, and see exactly what the AI was shown |

## How it's organised

```
carrel/
├── docs/        how it works: product, architecture, technologies, skills, data, evaluation, build plan
├── backend/     the service: reads pages, finds passages, writes and checks answers (FastAPI + LangGraph, Railway)
└── frontend/    the website (Next.js, Vercel)
```

Start with [`docs/PRODUCT.md`](docs/PRODUCT.md) for the what, and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the how.

## Try it on your computer

You need [uv](https://docs.astral.sh/uv/), Node.js 22+ and pnpm. Without API keys it runs in a free demo mode.

```bash
cd backend && uv sync && uv run python -m app.ingest.run && uv run uvicorn app.main:app --port 8001
cd frontend && cp .env.example .env.local && pnpm install && pnpm dev   # open http://localhost:3000
```

## About the library content

Carrel's demo uses a small snapshot of public help pages from a few libraries, fetched politely (respecting each site's robots.txt). Every answer links back to the original page, and each library is credited on the About page. See [`docs/DATA.md`](docs/DATA.md).
