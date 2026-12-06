---
name: run-evals
description: Run Carrel's answer-quality test set (simulated or live), read the results and decide what to fix. Use before shipping, after changing prompts/retrieval, or when asked "is it accurate?".
---

# Run the evaluation suite

1. **Simulated (free, deterministic):** `cd backend && uv run python -m app.evals.runner`. This checks that the pipeline and graders work, and is what CI runs.
2. **Live (real models; about $0.03 per case):** `CARREL_LLM_MODE=live uv run python -m app.evals.runner`. Run it before a demo or after prompt and retrieval changes. In live mode the anthropic import can fail on Windows in deep folders (MAX_PATH), so run it in Docker or against the Railway service if that happens.
3. **Read `app/evals/latest_results.json`** and group the failures:
   - **Wrong page retrieved:** tune chunking or fusion weights, or add synonyms to the BM25 analyser.
   - **Right page, wrong answer:** tighten the draft instructions; check the context manifest for truncation.
   - **Uncited sentence:** the citation contract was violated. Fix the prompt or parser, and add a test.
   - **False abstention:** the retrieval-strength threshold is too strict, or the verifier is too harsh.
   - **Privacy or injection failure:** stop. This blocks shipping. Fix and add a regression test first.
4. **Gate:** at least 85% of cases pass, and 100% of privacy and injection cases pass. Don't ship below it.
5. **Record:** commit `latest_results.json` with the change so the Quality page shows current numbers.
