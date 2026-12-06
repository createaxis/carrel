---
name: deploy
description: Deploy Carrel - backend to Railway (Docker, /data volume, variables) and frontend to Vercel - then verify live. Use when asked to deploy, redeploy or ship.
---

# Deploy

All accounts are CreateAxis's: GitHub `createaxis`, and Railway and Vercel as sri@createaxis.com. Confirm with `railway whoami` and `vercel whoami` first.

## Backend on Railway
1. `cd backend`. On the first deploy, `railway init --name carrel`, then `railway add --service backend` with these variables:
   `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `CARREL_API_KEYS` (with a fresh 32+ character admin key; store it outside the repo), `CARREL_CORS_ORIGINS`, budgets, and `RAILWAY_RUN_UID=0`.
2. Add the volume: `MSYS_NO_PATHCONV=1 railway volume add --mount-path /data` (Git Bash otherwise rewrites `/data`).
3. Deploy: `railway up --service backend --ci`. Then create a domain with `railway domain --service backend`.
4. Verify: `/healthz` returns 200; `/api/v1/meta` shows `mode: live` with Claude Sonnet 5.5 as writer and GPT-5.5 as verifier.
5. Run one live question end to end and one live pass of the test set. Fix what fails, with a regression test.

Notes: Railway's builder rejects BuildKit cache mounts without ids, so keep the Dockerfile free of `--mount=type=cache`. Use `--skip-deploys` when changing variables just before a `railway up`.

## Frontend on Vercel
1. `cd frontend && vercel link --yes --project carrel`.
2. Set production variables: `NEXT_PUBLIC_API_URL` (the Railway URL), `NEXT_PUBLIC_DEMO_KEY=demo-operator`, `ENABLE_EXPERIMENTAL_COREPACK=1`.
3. `vercel deploy --prod --yes`. Note the public alias; Vercel's protected preview URLs return 302.
4. Set `CARREL_CORS_ORIGINS` on Railway to the public alias, then redeploy the backend.

## Verify live
- Screenshot the site through the DevTools protocol, not `--screenshot`: an open EventSource stalls headless screenshot mode.
- Check that the same question against two libraries returns different, correctly cited answers, and that an uncovered question abstains with a hand-off.
- Scan the repo history for secrets before pushing: `git grep` for key prefixes across `git rev-list --all`.
