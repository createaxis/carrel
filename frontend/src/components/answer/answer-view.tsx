"use client";

import { Check, CircleDashed, ExternalLink, Loader2, ShieldCheck, Sparkles } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { STEPS, STEP_LABEL, type AskState, type Step } from "@/hooks/use-ask";
import type { Citation } from "@/lib/types";
import { cn } from "@/lib/utils";

/** The live pipeline as friendly steps. */
export function ProgressSteps({ state, extra }: { state: AskState; extra?: Step[] }) {
  const steps: Step[] = [...STEPS, ...(extra ?? [])];
  return (
    <ol className="flex flex-wrap gap-1.5" aria-label="Progress">
      {steps.map((s) => {
        const st = state.steps[s];
        return (
          <li key={s} className={cn("flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[12px] font-medium transition-colors duration-300",
            st === "done" ? "border-[#cdeedd] bg-[#ecfaf3] text-mint" : st === "active" ? "border-iris-200 bg-iris-50 text-iris-700" : "border-border text-ink-400")}>
            {st === "done" ? <Check className="size-3" strokeWidth={3} /> : st === "active" ? <Loader2 className="size-3 animate-spin" /> : <CircleDashed className="size-3" />}
            {STEP_LABEL[s]}
          </li>
        );
      })}
    </ol>
  );
}

const CONF: Record<string, { label: string; cls: string; tip: string }> = {
  high: { label: "High confidence", cls: "chip-mint", tip: "Strong match in the pages, and every sentence was confirmed by the second AI." },
  medium: { label: "Medium confidence", cls: "chip-amber", tip: "Confirmed by the second AI, but the match took a second search or was partial." },
  low: { label: "Not sure", cls: "chip-rose", tip: "The pages don't clearly answer this." },
};

export function ConfidenceChip({ level }: { level?: string }) {
  const c = CONF[level ?? "low"] ?? CONF.low;
  return <span className={cn("chip", c.cls)} title={c.tip}>{c.label}</span>;
}

/** Renders the answer text with [n] markers turned into clickable source chips. */
export function AnswerText({ text, citations, streaming }: { text: string; citations: Citation[]; streaming?: boolean }) {
  const byN = new Map(citations.map((c) => [c.n, c]));
  const md = text.replace(/\[(\d+)\]/g, (_, n) => `\`§${n}\``);
  return (
    <div className="text-[16.5px] leading-[1.75] text-ink-900" aria-live="polite">
      <ReactMarkdown
        components={{
          p: (p) => <p className="my-1.5" {...p} />,
          ul: (p) => <ul className="my-2 space-y-1.5 pl-5 [list-style:disc] marker:text-iris-400" {...p} />,
          code: ({ children }) => {
            const s = String(children);
            if (!s.startsWith("§")) return <code className="rounded bg-[#f3f4fa] px-1 font-mono text-[13px]">{children}</code>;
            const n = Number(s.slice(1));
            const c = byN.get(n);
            return (
              <a href={c?.url || `#src-${n}`} target={c?.url ? "_blank" : undefined} rel="noreferrer" title={c?.question}
                 className="mx-0.5 inline-grid h-[20px] min-w-[20px] place-items-center rounded-md bg-iris-100 px-1 align-[2px] text-[11.5px] font-bold text-iris-700 no-underline transition-colors hover:bg-iris-500 hover:text-white">
                {n}
              </a>
            );
          },
        }}
      >
        {md}
      </ReactMarkdown>
      {streaming && <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse rounded-sm bg-iris-500 align-middle" />}
    </div>
  );
}

export function SourceCards({ citations }: { citations: Citation[] }) {
  if (!citations.length) return null;
  return (
    <div className="mt-5">
      <div className="mb-2 text-[11px] font-semibold tracking-[.14em] text-ink-400 uppercase">Sources</div>
      <div className="grid gap-2.5 sm:grid-cols-2">
        {citations.map((c) => (
          <a key={c.n} id={`src-${c.n}`} href={c.url || undefined} target="_blank" rel="noreferrer"
             className="group rounded-xl border border-border bg-white p-3.5 transition-all hover:-translate-y-0.5 hover:border-iris-200 hover:shadow-[0_10px_24px_-18px_rgba(69,55,184,.6)]">
            <div className="flex items-start gap-2.5">
              <span className="grid size-6 shrink-0 place-items-center rounded-md bg-iris-100 text-[12px] font-bold text-iris-700">{c.n}</span>
              <div className="min-w-0">
                <div className="flex items-center gap-1.5 text-[13.5px] font-semibold text-ink-900">
                  <span className="truncate">{c.question}</span>
                  {c.url && <ExternalLink className="size-3.5 shrink-0 text-ink-400 group-hover:text-iris-600" />}
                </div>
                <div className="mt-0.5 text-[12px] text-ink-400">{c.library} · {c.topic}</div>
                <p className="mt-1.5 line-clamp-3 text-[12.5px] leading-relaxed text-ink-600">{c.excerpt}</p>
              </div>
            </div>
          </a>
        ))}
      </div>
    </div>
  );
}

export function CheckedBadge({ state }: { state: AskState }) {
  const v = state.verify;
  if (!v || !v.verdicts.length) return null;
  const ok = v.verdicts.filter((x) => x.verdict === "supported").length;
  const vendor = v.verifier.split(":").slice(-1)[0] || v.verifier;
  return (
    <span className="inline-flex items-center gap-1.5 text-[12.5px] text-ink-600" title={v.summary}>
      <ShieldCheck className="size-4 text-mint" />
      Checked by <b className="font-semibold text-ink-900">{vendor}</b> · {ok} of {v.verdicts.length} sentences confirmed
    </span>
  );
}

export function MemoryNote({ state }: { state: AskState }) {
  const hit = state.memory?.approved_reply;
  if (!hit) return null;
  return (
    <p className="mt-3 flex items-center gap-1.5 text-[12.5px] text-iris-700">
      <Sparkles className="size-3.5" /> Includes a reply a librarian approved earlier for a similar question.
    </p>
  );
}
