# frontend/AGENTS.md

Next.js app for Carrel. The root [`AGENTS.md`](../AGENTS.md) rules apply; this file adds frontend specifics.

<!-- Next.js 16 note: APIs and conventions may differ from older versions. Read node_modules/next/dist/docs/ before using an unfamiliar API, and heed deprecation notices. -->

## Pages (target)

| Route | Audience | Content |
|---|---|---|
| `/` | everyone | What Carrel is, how it works in 3 steps, "Try it" |
| `/ask` | patrons | Library switcher, example chips, streaming answer with `[n]` citation chips, confidence, sources list, "Pass to a librarian" |
| `/desk` | librarians | Inbox, draft review (approve, edit or discard), content gaps |
| `/quality` | managers | Test-set results in plain words, cost and time per answer, "Run the test set" |
| `/ask/[id]` | evaluators | Replay of one answer: trace, model-call ledger, "What the model saw" |
| `/about` | everyone | Sources and attribution for each library, privacy notes |

## Rules

- **Next.js 16.5, React 19.3, Tailwind 4.3, shadcn base-nova on Base UI** (Tabs use `value`/`onValueChange`; Dialog uses `open`/`onOpenChange`).
- **Design language:** CreateAxis tokens (iris, sky, ink, aqua, mint, amber, rose; Hanken Grotesk, Instrument Serif accent, JetBrains Mono). Pill buttons, glass nav, soft gradients. Calm motion (180, 280 or 480 ms, ease `(.22,1,.36,1)`), respecting reduced motion. A warmer "paper" surface for answers fits the library theme.
- **Plain English in every label.** Patrons see "Sources", "How sure is this?" and "Pass to a librarian", never jargon.
- **Don't** show framework or "concept" names in the UI. Show behaviour: "Checked by GPT-5.5 · 3 of 3 sentences supported".
- **Don't** use vendor product names or logos for library software.
- **Streaming:** one `EventSource` per answer, folded into a reducer (see Switchyard's `use-run.ts` pattern). The API URL comes from `NEXT_PUBLIC_API_URL`, falling back to `http://localhost:8001`.
- **Citations:** convert `[n]` in markdown to chips that scroll to and highlight the matching source card; open the source URL in a new tab.
- **Accessibility:** keyboard reachable, visible focus, `aria-live="polite"` on the streaming answer, colour contrast ≥ 4.5:1.
- **State:** derive UI state from data; no `setState` inside effects for derived values (the lint rule enforces this).

## Commands

```bash
pnpm install
cp .env.example .env.local
pnpm dev            # http://localhost:3000
pnpm lint && pnpm build
```
