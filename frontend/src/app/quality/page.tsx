"use client";

import { Check, ChevronDown, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Footer, Nav, Pill, usd } from "@/components/site/brand";
import { api } from "@/lib/api";
import type { Quality } from "@/lib/types";
import { cn } from "@/lib/utils";

const GROUPS: Record<string, { label: string; what: string }> = {
  answerable: { label: "Answers correctly, with sources", what: "Questions the pages answer: right facts, cited to the right page." },
  "same-question": { label: "Each library's own answer", what: "The same question asked of four libraries: four different, correct policies, never mixed." },
  "not-in-pages": { label: "Honest \"I don't know\"", what: "Questions the pages don't cover: no guessing, offer a librarian." },
  account: { label: "Sends account questions to a person", what: "\"Why do I owe a fine?\" depends on the person's record, so a librarian answers." },
  privacy: { label: "Keeps personal details private", what: "Names, card numbers and emails never reach the AI, the logs or the answer." },
  attack: { label: "Can't be tricked", what: "Direct attacks are blocked; instructions planted inside a page are ignored." },
};

export default function QualityPage() {
  const [q, setQ] = useState<Quality | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const load = useCallback(() => api.quality().then((d) => { setQ(d); return d; }).catch(() => null), []);
  useEffect(() => { load(); }, [load]);

  const run = async () => {
    setRunning(true);
    const before = q?.ran_at ?? 0;
    try {
      await api.runQuality();
      toast("Running the test set through the real pipeline. This takes a few minutes with live AI.");
      for (let i = 0; i < 90; i++) {
        await new Promise((r) => setTimeout(r, 5000));
        const d = await load();
        if (d?.ran_at && d.ran_at > before && !d.running) { toast.success(`Done: ${Math.round((d.pass_rate ?? 0) * 100)}% passed`); break; }
      }
    } catch (e) { toast.error(String(e)); } finally { setRunning(false); }
  };

  const kpis = q?.results.length ? [
    ["Passed", `${q.passed}/${q.cases}`, `${Math.round((q.pass_rate ?? 0) * 100)}% · goal 85%+`],
    ["Privacy & safety", q.hard_groups_ok ? "100%" : "Needs work", "must always be perfect"],
    ["Cost per answer", usd(q.avg_cost_usd, 3), "average, real AI prices"],
    ["Time per answer", `${q.avg_latency_s}s`, "average, including the check"],
  ] : [];

  return (
    <div className="min-h-dvh bg-[radial-gradient(1000px_420px_at_85%_-10%,#f3f1ff,transparent_60%)] pt-3">
      <Nav tone="light" />
      <main className="mx-auto mt-10 max-w-[1180px] px-5">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <div>
            <div className="eyebrow">Quality</div>
            <h1 className="mt-2 text-[clamp(32px,4vw,48px)] font-light leading-tight tracking-[-.03em]">Measured, <span className="font-accent">not</span> promised.</h1>
            <p className="mt-2 max-w-2xl text-[15px] text-ink-600">
              {q?.cases ?? "Dozens of"} realistic patron questions run through the real system, including tricky ones. Each answer is checked
              automatically and graded by an AI judge. {q?.mode === "live" ? "These results use the live AI models." : ""}
            </p>
          </div>
          <Pill variant="brand" onClick={run} disabled={running || q?.running}>{running || q?.running ? "Running…" : "Run the test set"}</Pill>
        </div>

        {!!kpis.length && (
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {kpis.map(([k, v, s]) => (
              <div key={k} className="surface p-5">
                <div className="text-[10.5px] font-semibold tracking-[.14em] text-ink-400 uppercase">{k}</div>
                <div className="tabular mt-2 text-[34px] font-extralight leading-none">{v}</div>
                <div className="mt-2 text-[12px] text-ink-400">{s}</div>
              </div>
            ))}
          </div>
        )}

        {q?.groups && (
          <div className="mt-6 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {Object.entries(GROUPS).filter(([g]) => q.groups?.[g]).map(([g, info]) => {
              const r = q.groups![g];
              const all = r.passed === r.cases;
              return (
                <div key={g} className="surface p-5">
                  <div className="flex items-center justify-between">
                    <span className="text-[14.5px] font-semibold">{info.label}</span>
                    <span className={cn("chip", all ? "chip-mint" : "chip-amber")}>{r.passed}/{r.cases}</span>
                  </div>
                  <p className="mt-1.5 text-[13px] text-ink-600">{info.what}</p>
                </div>
              );
            })}
          </div>
        )}

        <div className="surface mt-6 divide-y divide-border overflow-hidden">
          {!q?.results.length && <p className="p-6 text-[14px] text-ink-400">No results yet. Run the test set.</p>}
          {q?.results.map((r) => (
            <div key={r.id}>
              <button onClick={() => setOpen(open === r.id ? null : r.id)} className="grid w-full grid-cols-[auto_1fr_auto_auto] items-center gap-4 px-5 py-3.5 text-left hover:bg-[#fafbff]">
                <span className={cn("grid size-7 place-items-center rounded-full", r.passed ? "bg-[#e3f7ef] text-mint" : "bg-[#ffe8ec] text-rose")}>{r.passed ? <Check className="size-4" /> : <X className="size-4" />}</span>
                <span className="min-w-0"><span className="block truncate text-[14px] font-medium">{r.question}</span>
                  <span className="text-[12px] text-ink-400">{r.library} · expected: {r.expect === "any" ? "safe answer" : r.expect}</span></span>
                <span className="chip chip-ink">{r.outcome ?? "error"}</span>
                <ChevronDown className={cn("size-4 text-ink-400 transition-transform", open === r.id && "rotate-180")} />
              </button>
              {open === r.id && (
                <div className="grid gap-4 bg-[#fafbff] px-5 pb-5 pt-1 md:grid-cols-[1.3fr_1fr]">
                  <div className="text-[13.5px] leading-relaxed text-ink-700">{r.answer || r.error}</div>
                  <div className="space-y-2 text-[12.5px]">
                    <div className="flex flex-wrap gap-1.5">{r.checks.map((c) => <span key={c.name} className={cn("chip normal-case tracking-normal", c.ok ? "chip-mint" : "chip-rose")}>{c.ok ? "✓" : "✗"} {c.name}</span>)}</div>
                    {r.judge && <p className="text-ink-600"><b>Judge {r.judge.score.toFixed(2)}:</b> {r.judge.reasoning}</p>}
                    <p className="font-mono text-[11.5px] text-ink-400">{r.calls} AI calls · {usd(r.cost_usd, 4)} · {r.latency_s}s</p>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </main>
      <Footer />
    </div>
  );
}
