"use client";

import { ArrowLeft, BookOpenCheck, Brain, Database, GitFork, PenLine, Repeat, Search, ShieldCheck, ShieldHalf, Sparkles } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { AnswerText, ProgressSteps } from "@/components/answer/answer-view";
import { Footer, Nav, compact, usd } from "@/components/site/brand";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useAsk } from "@/hooks/use-ask";
import { api } from "@/lib/api";
import type { QuestionRow, Span } from "@/lib/types";
import { cn } from "@/lib/utils";

const VERDICT: Record<string, string> = { supported: "chip-mint", partly: "chip-amber", unsupported: "chip-rose" };

export default function UnderTheHoodPage() {
  return (
    <Suspense>
      <UnderTheHood />
    </Suspense>
  );
}

function UnderTheHood() {
  const { id } = useParams<{ id: string }>();
  const state = useAsk(id);
  const [row, setRow] = useState<QuestionRow | null>(null);
  const [spans, setSpans] = useState<Span[]>([]);
  const [open, setOpen] = useState<string | null>(null);
  const [call, setCall] = useState<Awaited<ReturnType<typeof api.call>> | null>(null);
  const done = state.status === "done" || state.status === "needs_review";

  useEffect(() => { api.question(id).then(setRow).catch(() => {}); }, [id, done]);
  useEffect(() => { if (done) api.trace(id).then(setSpans).catch(() => {}); }, [id, done]);
  const showCall = async (cid: string) => { setOpen(cid); setCall(null); try { setCall(await api.call(id, cid)); } catch { /* gone after restart */ } };

  const lastRetrieval = state.retrievals.at(-1);
  const t0 = spans.length ? Math.min(...spans.map((s) => s.start_ms)) : 0;
  const total = spans.length ? Math.max(...spans.map((s) => s.end_ms)) - t0 : 1;

  return (
    <div className="min-h-dvh bg-[radial-gradient(1000px_420px_at_85%_-10%,#f3f1ff,transparent_60%)] pt-3">
      <Nav tone="light" />
      <main className="mx-auto mt-8 max-w-[1180px] px-5">
        <Link href={row ? `/ask?id=${id}&lib=${row.library}&q=${encodeURIComponent(row.question)}` : "/ask"} className="inline-flex items-center gap-1.5 text-[13px] text-ink-600 hover:text-ink-900">
          <ArrowLeft className="size-4" /> Back to the answer
        </Link>
        <div className="eyebrow mt-4">Under the hood</div>
        <h1 className="mt-1 text-[clamp(26px,3vw,38px)] font-light tracking-[-.02em]">How this answer was made</h1>
        <p className="mt-1 text-[15px] text-ink-600">&ldquo;{row?.question ?? "…"}&rdquo; · {row?.library}</p>
        <div className="mt-4"><ProgressSteps state={state} /></div>

        <div className="mt-6 grid gap-5 lg:grid-cols-[minmax(0,1fr)_360px]">
          {/* step-by-step story */}
          <section className="surface p-6">
            <h2 className="text-[17px] font-semibold">Step by step</h2>
            <ol className="relative mt-4 space-y-5 before:absolute before:bottom-2 before:left-[15px] before:top-2 before:w-px before:bg-border">
              <Step icon={<ShieldHalf className="size-4" />} title="Protect privacy and screen the question">
                {state.guard ? (state.guard.allowed ? (
                  <p>{state.guard.redacted ? "Personal details were removed before anything was stored or sent to an AI: " + state.guard.findings.filter((f) => f.rule.startsWith("pii.")).map((f) => f.detail).join(", ") + "." : "No personal details found. No attack patterns found."}</p>
                ) : <p className="text-rose">Blocked before any AI was called: {state.guard.findings.map((f) => f.detail).join("; ")}</p>) : <Wait />}
              </Step>
              {state.memory && (
                <Step icon={<Database className="size-4" />} title="Check memory">
                  <p>{state.memory.history ? `${state.memory.history} earlier question(s) in this conversation were used to understand follow-ups.` : "No earlier questions in this conversation."}
                    {" "}{state.memory.approved_reply ? `Found a librarian-approved reply to a similar question (${Math.round(state.memory.approved_reply.similarity * 100)}% similar).` : "No librarian-approved reply matched."}</p>
                </Step>
              )}
              {state.route && (
                <Step icon={<GitFork className="size-4" />} title="Understand the question">
                  <p><span className={cn("chip mr-1.5", state.route.route === "answer" ? "chip-iris" : "chip-amber")}>{state.route.route === "answer" ? "Answer from the pages" : state.route.route === "handoff" ? "Needs a librarian" : "Off topic"}</span>{state.route.reason}</p>
                  {state.route.route === "answer" && <p className="mt-1 font-mono text-[12px] text-ink-400">search: {state.route.search_query}</p>}
                </Step>
              )}
              {state.retrievals.map((r) => (
                <Step key={r.attempt} icon={r.attempt > 1 ? <Repeat className="size-4" /> : <Search className="size-4" />} title={r.attempt > 1 ? "Search again with different words" : "Find the right pages"}>
                  <p>{r.manifest.filter((m) => m.included).length} passages chosen ({r.mode === "hybrid" ? "keywords + meaning" : "keywords"}). Match strength:</p>
                  <div className="mt-1.5 flex items-center gap-2"><div className="h-2 w-48 rounded-full bg-ink-100"><div className={cn("h-full rounded-full", r.strength >= 0.4 ? "bg-iris-500" : "bg-amber")} style={{ width: `${Math.round(r.strength * 100)}%` }} /></div><span className="tabular text-[12px] text-ink-600">{Math.round(r.strength * 100)}%</span></div>
                </Step>
              ))}
              {state.draft && (
                <Step icon={<PenLine className="size-4" />} title="Write a draft (Claude)">
                  {state.draft.skipped ? <p>{state.draft.reason} No AI call was spent on writing.</p> : (
                    <ul className="space-y-1">{(state.draft.sentences ?? []).map((s, i) => <li key={i}>&ldquo;{s.text}&rdquo; <span className="font-mono text-[11.5px] text-iris-600">{s.citations.map((n) => `[${n}]`).join("")}</span></li>)}</ul>
                  )}
                </Step>
              )}
              {state.verify && (
                <Step icon={<ShieldCheck className="size-4" />} title={`Independent check (${state.verify.verifier.split(":").slice(-1)[0]})`}>
                  <ul className="space-y-1.5">{state.verify.verdicts.map((v) => (
                    <li key={v.index}><span className={cn("chip mr-1.5", VERDICT[v.verdict])}>{v.verdict}</span>sentence {v.index + 1}: {v.note}</li>
                  ))}</ul>
                </Step>
              )}
              {state.decisions.map((d, i) => (
                <Step key={i} icon={<Brain className="size-4" />} title="Decide">
                  <p>{d.decision === "answer" ? `All ${d.total} sentences confirmed, so the answer goes out.` : d.decision === "answer_partial" ? `Only confirmed sentences (${d.supported} of ${d.total}) were kept.` : d.decision === "retry" ? "Not good enough yet: search again with different words." : "Not enough evidence: say so honestly and offer a librarian."}</p>
                </Step>
              ))}
              {state.final && (
                <Step icon={<BookOpenCheck className="size-4" />} title="Final answer">
                  <div className="rounded-xl bg-[#fcfbff] p-3 ring-1 ring-[#efedff]"><AnswerText text={state.final.answer} citations={state.final.citations} /></div>
                </Step>
              )}
              {state.reviewed && (
                <Step icon={<Sparkles className="size-4" />} title="Librarian decision">
                  <p>{state.reviewed.action === "approve" ? `Approved${state.reviewed.edited ? " after editing" : ""} and sent. Saved as a trusted reply for similar questions.` : "Discarded. Nothing was sent."}</p>
                </Step>
              )}
            </ol>
          </section>

          <aside className="space-y-5">
            <section className="surface p-5">
              <h2 className="text-[15px] font-semibold">Cost and speed</h2>
              <div className="mt-3 grid grid-cols-3 gap-2 text-center">
                <Kpi v={String(state.totals?.calls ?? row?.summary.calls ?? 0)} k="AI calls" />
                <Kpi v={usd(state.totals?.cost_usd ?? row?.summary.cost_usd, 3)} k="cost" />
                <Kpi v={spans.length ? `${(total / 1000).toFixed(1)}s` : "…"} k="time" />
              </div>
              <ul className="mt-4 divide-y divide-border">
                {state.calls.map((c) => (
                  <li key={c.id}>
                    <button onClick={() => showCall(c.id)} className="flex w-full items-center justify-between gap-2 py-2 text-left text-[12.5px] hover:text-iris-700">
                      <span><b className="font-semibold">{c.purpose}</b> <span className="text-ink-400">· {c.model.split(":").slice(-1)[0]}</span></span>
                      <span className="tabular text-ink-400">{compact(c.input_tokens + c.output_tokens)} tok · {usd(c.cost_usd, 4)}</span>
                    </button>
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-[11.5px] text-ink-400">Click a call to see the exact prompt and response.</p>
            </section>
            {lastRetrieval && (
              <section className="surface p-5">
                <h2 className="text-[15px] font-semibold">What the AI was shown</h2>
                <ul className="mt-3 space-y-2">
                  {lastRetrieval.manifest.map((m) => (
                    <li key={m.chunk_id} className={cn("rounded-lg border p-2.5 text-[12px]", m.included ? "border-border bg-white" : "border-dashed border-border opacity-60")}>
                      <div className="flex items-start gap-2">
                        {m.n && <span className="grid size-5 shrink-0 place-items-center rounded bg-iris-100 text-[11px] font-bold text-iris-700">{m.n}</span>}
                        <span className="font-medium text-ink-900">{m.question ?? m.chunk_id}</span>
                      </div>
                      <div className="mt-1 text-ink-400">{m.reason}{m.cosine !== undefined && m.cosine > 0 ? ` · meaning ${Math.round(m.cosine * 100)}%` : ""}</div>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </aside>
        </div>

        {spans.length > 0 && (
          <section className="surface mt-5 p-6">
            <h2 className="text-[17px] font-semibold">Timing</h2>
            <div className="mt-3 space-y-1">
              {spans.filter((s) => s.kind !== "run").map((s) => (
                <div key={s.span_id} className="grid grid-cols-[180px_1fr_60px] items-center gap-3 text-[12px]">
                  <span className="truncate font-mono text-ink-600">{s.name}</span>
                  <div className="relative h-2.5 rounded bg-ink-100/60">
                    <div className={cn("absolute h-full rounded", s.kind === "llm" ? "bg-iris-500" : s.kind === "tool" ? "bg-aqua" : "bg-ink-400/60")}
                      style={{ left: `${((s.start_ms - t0) / total) * 100}%`, width: `${Math.max(0.6, ((s.end_ms - s.start_ms) / total) * 100)}%` }} />
                  </div>
                  <span className="tabular text-right text-ink-400">{Math.round(s.end_ms - s.start_ms)}ms</span>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>

      <Dialog open={!!open} onOpenChange={(o) => !o && setOpen(null)}>
        <DialogContent className="max-h-[85vh] overflow-auto sm:max-w-3xl">
          <DialogHeader><DialogTitle>{call ? `${call.purpose} · ${call.model}` : "Loading…"}</DialogTitle></DialogHeader>
          {call && (
            <div className="space-y-3 text-[12.5px]">
              {call.request.map((m, i) => (
                <div key={i}><div className="mb-1 font-semibold uppercase tracking-wider text-ink-400">{m.role}</div>
                  <pre className="whitespace-pre-wrap rounded-lg bg-[#f6f7fc] p-3 font-mono text-[11.5px] leading-relaxed">{m.content}</pre></div>
              ))}
              <div><div className="mb-1 font-semibold uppercase tracking-wider text-ink-400">response</div>
                <pre className="whitespace-pre-wrap rounded-lg bg-[#f2fbf6] p-3 font-mono text-[11.5px] leading-relaxed">{call.response}</pre></div>
            </div>
          )}
        </DialogContent>
      </Dialog>
      <Footer />
    </div>
  );
}

function Step({ icon, title, children }: { icon: React.ReactNode; title: string; children: React.ReactNode }) {
  return (
    <li className="relative flex gap-3">
      <span className="relative z-10 grid size-8 shrink-0 place-items-center rounded-full border border-border bg-white text-iris-600">{icon}</span>
      <div className="min-w-0 flex-1 pt-1 text-[14px] text-ink-700"><div className="mb-1 font-semibold text-ink-900">{title}</div>{children}</div>
    </li>
  );
}

function Kpi({ v, k }: { v: string; k: string }) {
  return <div className="rounded-xl bg-[#fafbff] py-2.5"><div className="tabular text-[18px] font-light">{v}</div><div className="text-[10.5px] font-semibold tracking-[.1em] text-ink-400 uppercase">{k}</div></div>;
}

function Wait() {
  return <p className="text-ink-400">Waiting…</p>;
}
