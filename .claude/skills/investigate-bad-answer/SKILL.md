---
name: investigate-bad-answer
description: Diagnose a wrong, uncited or wrongly refused Carrel answer from its question id (trace, ledger, context manifest, verifier verdicts) and turn the finding into a regression test. Use when someone reports a bad answer.
---

# Investigate a bad answer

1. **Get the question id** (from the URL `/ask/<id>` or `GET /api/v1/ask/<id>/events`).
2. **Replay the events** and note the path the answer took: router decision → retrieval → draft → verifier verdicts → decision (answer, retry, abstain).
3. **Look at "What the model saw"** (the context manifest): was the right page retrieved? Was it cut by the token budget? Was a page from the wrong library included?
4. **Read the verifier's per-sentence verdicts:** did it flag the problem? If it passed an unsupported sentence, the verifier instructions need work.
5. **Check the ledger** for retries, budget wind-down or provider errors.
6. **Classify** using the categories in the `run-evals` skill, then fix at the narrowest layer (data, chunking, retrieval, prompt, verifier or decision thresholds).
7. **Add the question** to `backend/app/evals/dataset.yaml`, with expected pages and must-include and must-not-include facts, so the bug can't come back.
8. **Re-run** tests and evals; the gate must pass.
