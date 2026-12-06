# Carrel backend

The service that reads the library pages, finds the right passages, writes cited answers, has them checked by a second AI, and hands off to librarians when unsure.

See [`AGENTS.md`](AGENTS.md) for layout and rules, and [`../docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md) for how it works.

```bash
uv sync
cp .env.example .env        # optional: add ANTHROPIC_API_KEY and OPENAI_API_KEY for live mode
uv run python -m app.ingest.run
uv run uvicorn app.main:app --port 8001
```

Without keys, everything runs in simulated mode for free.
