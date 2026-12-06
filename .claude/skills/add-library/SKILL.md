---
name: add-library
description: Add a new library's public help pages to Carrel (sources.yaml, polite fetch, snapshot, re-index, test cases). Use when asked to add, replace or remove a library.
---

# Add a library

1. **Pick pages.** Find the library's public FAQ, borrowing, hours, printing, rooms, accessibility and laptop-lending pages. Public only: no login, no search results, no staff areas.
2. **Check robots.txt** for the host. If any chosen path is disallowed, drop it. If the FAQ section is disallowed, choose a different library.
3. **Add an entry** to `backend/data/sources.yaml`:
   ```yaml
   - id: <short-slug>
     name: <Library name>
     homepage: <https://...>
     attribution: "Content © <Institution>. Quoted with links for demonstration."
     urls: [<https://...>, ...]   # 8–15 pages
   ```
4. **Fetch and snapshot:** `uv run python -m app.ingest.run --library <slug> --fetch` (honours robots.txt, 1 request every 2 s, 60-page cap).
5. **Inspect the snapshot** in `backend/data/snapshot/<slug>/`: navigation and footers removed, headings kept, no personal data. Fix the cleaner if not.
6. **Rebuild the index:** `uv run python -m app.ingest.run`.
7. **Add 3+ test cases** to `backend/app/evals/dataset.yaml`: two answerable questions (with expected pages) and one not covered by the pages.
8. **Run** `uv run pytest -q` and `uv run python -m app.evals.runner`; the gate must still pass.
9. **Update** the About page attribution if needed, then commit the `sources.yaml`, snapshot and dataset changes together.

To **remove** a library: delete its entry, its snapshot folder and its test cases, then re-index.
