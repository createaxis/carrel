"use client";

import { Check, Inbox, Lightbulb, Send, X } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { SourceCards } from "@/components/answer/answer-view";
import { Footer, Nav } from "@/components/site/brand";
import { useAsk } from "@/hooks/use-ask";
import { api } from "@/lib/api";
import type { GapCluster, QuestionRow } from "@/lib/types";
import { cn } from "@/lib/utils";

export default function DeskPage() {
  return (
    <Suspense>
      <Desk />
    </Suspense>
  );
}

function Desk() {
  const params = useSearchParams();
  const router = useRouter();
  const [items, setItems] = useState<QuestionRow[]>([]);
  const [gaps, setGaps] = useState<{ clusters: GapCluster[]; published: { id: string; title: string; library: string }[] }>({ clusters: [], published: [] });
  const selected = params.get("id") ?? items.find((i) => i.status === "needs_review")?.id ?? items[0]?.id ?? null;

  const load = useCallback(() => {
    api.desk().then(setItems).catch(() => {});
    api.gaps().then(setGaps).catch(() => {});
  }, []);
  useEffect(() => { load(); const t = setInterval(load, 4000); return () => clearInterval(t); }, [load]);

  const waiting = items.filter((i) => i.status === "needs_review").length;

  return (
    <div className="min-h-dvh bg-[radial-gradient(1000px_420px_at_85%_-10%,#fff3e6,transparent_60%)] pt-3">
      <Nav tone="light" />
      <main className="mx-auto mt-10 max-w-[1180px] px-5">
        <div className="eyebrow">Librarian desk</div>
        <h1 className="mt-2 text-[clamp(32px,4vw,48px)] font-light leading-tight tracking-[-.03em]">AI drafts. <span className="font-accent">You</span> decide.</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-600">
          Questions patrons passed to a librarian land here with a drafted reply and its sources. Approve, edit or discard.
          Nothing reaches a patron without your click, and approved replies help answer similar questions later.
        </p>

        <div className="mt-8 grid gap-5 lg:grid-cols-[320px_minmax(0,1fr)]">
          <aside className="surface overflow-hidden">
            <div className="flex items-center justify-between border-b border-border px-4 py-3">
              <span className="flex items-center gap-2 text-[14px] font-semibold"><Inbox className="size-4 text-iris-500" /> Inbox</span>
              {waiting > 0 && <span className="chip chip-amber">{waiting} waiting</span>}
            </div>
            {!items.length && <p className="p-5 text-[13.5px] text-ink-400">Nothing yet. On the Ask page, ask something the pages don&apos;t cover and press &ldquo;Pass to a librarian&rdquo;.</p>}
            <ul className="max-h-[560px] divide-y divide-border overflow-auto">
              {items.map((q) => (
                <li key={q.id}>
                  <button onClick={() => router.replace(`/desk?id=${q.id}`, { scroll: false })}
                    className={cn("w-full px-4 py-3 text-left transition-colors", selected === q.id ? "bg-iris-50" : "hover:bg-[#fafbff]")}>
                    <div className="line-clamp-2 text-[13.5px] font-medium text-ink-900">{q.question}</div>
                    <div className="mt-1 flex items-center gap-2 text-[11.5px] text-ink-400">
                      <span className={cn("chip", q.status === "needs_review" ? "chip-amber" : q.summary.decision?.action === "approve" ? "chip-mint" : "chip-ink")}>
                        {q.status === "needs_review" ? "Waiting for you" : q.summary.decision?.action === "approve" ? "Sent" : q.status === "done" ? "Discarded" : "Drafting…"}
                      </span>
                      {q.library}
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          </aside>
          {selected ? <DraftReview key={selected} id={selected} onDone={load} /> : <div className="surface grid place-items-center p-10 text-ink-400">Select a question</div>}
        </div>

        <Gaps gaps={gaps} reload={load} />
      </main>
      <Footer />
    </div>
  );
}

function DraftReview({ id, onDone }: { id: string; onDone: () => void }) {
  const state = useAsk(id);
  const [row, setRow] = useState<QuestionRow | null>(null);
  const [reply, setReply] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.question(id).then(setRow).catch(() => {}); }, [id, state.status]);
  const draft = state.review?.draft ?? "";
  const text = reply ?? draft;
  const waiting = state.status === "needs_review" && !state.reviewed;

  const decide = async (action: "approve" | "discard") => {
    setBusy(true);
    try {
      await api.decide(id, action, action === "approve" ? text : undefined);
      toast.success(action === "approve" ? "Reply approved and sent. Saved as a trusted answer for similar questions." : "Draft discarded. Nothing was sent.");
      onDone();
    } catch (e) { toast.error(String(e)); } finally { setBusy(false); }
  };

  return (
    <section className="surface p-6">
      <div className="text-[12px] font-semibold tracking-[.12em] text-ink-400 uppercase">{row?.library} · patron asked</div>
      <h2 className="mt-1 text-[20px] font-medium">{row?.question ?? "…"}</h2>
      {state.status === "running" && <p className="mt-4 text-[14px] text-ink-400">Carrel is drafting a reply from the library&apos;s pages…</p>}
      {(waiting || state.reviewed || row?.status === "done") && (
        <>
          <label className="mt-5 block text-[12px] font-semibold tracking-[.12em] text-ink-400 uppercase" htmlFor="reply">Drafted reply {waiting && "(you can edit it)"}</label>
          <textarea id="reply" value={state.reviewed && row?.answer ? row.answer : text} onChange={(e) => setReply(e.target.value)} disabled={!waiting} rows={6}
            placeholder="The pages don't cover this. Write the reply yourself."
            className="mt-2 w-full resize-y rounded-xl border border-border bg-[#fcfbff] p-3.5 text-[15px] leading-relaxed outline-none focus:border-iris-300 focus:ring-2 focus:ring-iris-100 disabled:opacity-80" />
          {state.review?.note && <p className="mt-2 rounded-lg bg-[#fff7ec] p-2.5 text-[13px] text-ink-700"><b>Note for you:</b> {state.review.note}</p>}
          {waiting ? (
            <div className="mt-4 flex flex-wrap gap-2">
              <button disabled={busy || !text.trim()} onClick={() => decide("approve")} className="btn-pill btn-brand h-11 disabled:opacity-60">
                <span className="flex items-center gap-1.5"><Send className="size-4" /> Approve and send</span>
              </button>
              <button disabled={busy} onClick={() => decide("discard")} className="btn-pill btn-secondary h-11 pr-5">
                <span className="flex items-center gap-1.5"><X className="size-4" /> Discard</span>
              </button>
            </div>
          ) : (
            <p className="mt-3 flex items-center gap-1.5 text-[13.5px] text-mint"><Check className="size-4" />
              {(state.reviewed?.action ?? row?.summary.decision?.action) === "approve" ? "Approved and sent." : "Discarded. Nothing was sent."}</p>
          )}
          <SourceCards citations={state.review?.citations ?? []} />
        </>
      )}
    </section>
  );
}

function Gaps({ gaps, reload }: { gaps: { clusters: GapCluster[]; published: { id: string; title: string; library: string }[] }; reload: () => void }) {
  const [busy, setBusy] = useState<string | null>(null);
  const suggest = async (c: GapCluster) => {
    setBusy(c.cluster_key);
    try { await api.suggest(c); reload(); } catch (e) { toast.error(String(e)); } finally { setBusy(null); }
  };
  const decide = async (sid: string, action: "approve" | "discard") => {
    try { await api.gapDecide(sid, action); toast.success(action === "approve" ? "FAQ entry approved for publishing." : "Suggestion discarded."); reload(); }
    catch (e) { toast.error(String(e)); }
  };
  return (
    <section className="mt-10">
      <div className="flex items-center gap-2"><Lightbulb className="size-5 text-amber" /><h2 className="text-[22px] font-light tracking-tight">Content gaps</h2></div>
      <p className="mt-1 max-w-2xl text-[14px] text-ink-600">Questions the pages couldn&apos;t answer, grouped by topic. Carrel can draft a new FAQ entry for each; a librarian checks it before it&apos;s published.</p>
      {!gaps.clusters.length && <p className="surface mt-4 p-5 text-[13.5px] text-ink-400">No gaps yet. They appear when Carrel says &ldquo;I couldn&apos;t find this&rdquo;.</p>}
      <div className="mt-4 grid gap-3 md:grid-cols-2">
        {gaps.clusters.slice(0, 8).map((c) => (
          <div key={c.cluster_key} className="surface p-5">
            <div className="flex items-center justify-between"><span className="chip chip-ink">{c.library}</span><span className="text-[12px] text-ink-400">{c.count} question{c.count > 1 && "s"}</span></div>
            <ul className="mt-2.5 space-y-1 text-[13.5px] text-ink-700">{c.questions.slice(0, 3).map((q) => <li key={q}>&ldquo;{q}&rdquo;</li>)}</ul>
            {!c.suggestion && (
              <button disabled={busy === c.cluster_key} onClick={() => suggest(c)} className="btn-pill btn-secondary mt-3 h-9 pr-4 text-[13px]">
                <span>{busy === c.cluster_key ? "Drafting…" : "Suggest an FAQ entry"}</span>
              </button>
            )}
            {c.suggestion && (
              <div className="mt-3 rounded-xl bg-[#fafbff] p-3.5 ring-1 ring-border">
                <div className="text-[14px] font-semibold">{c.suggestion.title}</div>
                <p className="mt-1 text-[13px] text-ink-600">{c.suggestion.draft_answer}</p>
                {c.suggestion.status === "staged" ? (
                  <div className="mt-2.5 flex gap-2">
                    <button onClick={() => decide(c.suggestion!.id, "approve")} className="chip chip-mint cursor-pointer normal-case tracking-normal">Approve</button>
                    <button onClick={() => decide(c.suggestion!.id, "discard")} className="chip chip-ink cursor-pointer normal-case tracking-normal">Discard</button>
                  </div>
                ) : <span className={cn("chip mt-2.5", c.suggestion.status === "published" ? "chip-mint" : "chip-ink")}>{c.suggestion.status}</span>}
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
