"use client";

import { ArrowRight, BookOpen, HandHelping, Microscope, Search } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { AnswerText, CheckedBadge, ConfidenceChip, MemoryNote, ProgressSteps, SourceCards } from "@/components/answer/answer-view";
import { Footer, Nav, usd } from "@/components/site/brand";
import { useAsk } from "@/hooks/use-ask";
import { api } from "@/lib/api";
import type { Meta } from "@/lib/types";
import { cn } from "@/lib/utils";

export default function AskPage() {
  return (
    <Suspense>
      <Ask />
    </Suspense>
  );
}

function Ask() {
  const params = useSearchParams();
  const router = useRouter();
  const [meta, setMeta] = useState<Meta | null>(null);
  const [metaErr, setMetaErr] = useState<string | null>(null);
  const [lib, setLib] = useState(params.get("lib") ?? "iit");
  const [question, setQuestion] = useState(params.get("q") ?? "");
  const [asked, setAsked] = useState(params.get("q") ?? "");
  const [busy, setBusy] = useState(false);
  const [thread] = useState(() => Math.random().toString(36).slice(2, 12));
  const id = params.get("id");
  const state = useAsk(id);

  useEffect(() => { api.meta().then(setMeta).catch((e) => setMetaErr(String(e))); }, []);
  const library = meta?.libraries.find((l) => l.id === lib);

  const ask = async (q: string, libId = lib) => {
    if (!q.trim() || busy) return;
    setBusy(true);
    try {
      const { question_id } = await api.ask(q.trim(), libId, `${thread}-${libId}`);
      setAsked(q.trim());
      setLib(libId);
      router.replace(`/ask?id=${question_id}&lib=${libId}&q=${encodeURIComponent(q.trim())}`, { scroll: false });
    } catch (e) {
      toast.error(String(e).replace(/^.*?: /, ""));
    } finally {
      setBusy(false);
    }
  };

  const handoff = async () => {
    if (!id) return;
    try {
      const { desk_id } = await api.handoff(id);
      toast.success("Passed to a librarian. They'll review a drafted reply before anything is sent.", {
        action: { label: "Open desk", onClick: () => router.push(`/desk?id=${desk_id}`) },
      });
    } catch (e) { toast.error(String(e)); }
  };

  const final = state.final;
  const running = !!id && state.status === "running";
  const text = final?.answer ?? state.streamed;
  const others = useMemo(() => (meta?.libraries ?? []).filter((l) => l.id !== lib), [meta, lib]);

  return (
    <div className="min-h-dvh bg-[radial-gradient(1100px_480px_at_80%_-10%,#e4ecfd_0%,transparent_60%),radial-gradient(900px_400px_at_0%_0%,#f3f1ff_0%,transparent_60%)] pt-3">
      <Nav tone="light" />
      <main className="mx-auto mt-10 max-w-[1080px] px-5">
        <div className="eyebrow">Ask the library</div>
        <h1 className="mt-2 text-[clamp(32px,4vw,48px)] font-light leading-tight tracking-[-.03em]">
          Ask anything. Get the answer <span className="font-accent">and the page</span>.
        </h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-600">
          Carrel answers only from the chosen library&apos;s own public help pages. Every fact links to its source. If the pages
          don&apos;t say, it tells you, and offers a librarian.
        </p>
        {metaErr && <p className="mt-4 rounded-lg bg-[#fff0f2] p-3 text-[13px] text-rose">Can&apos;t reach the Carrel service right now ({metaErr}).</p>}

        {/* library picker */}
        <div className="mt-7 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4" role="radiogroup" aria-label="Choose a library">
          {(meta?.libraries ?? []).map((l) => (
            <button key={l.id} role="radio" aria-checked={lib === l.id} onClick={() => setLib(l.id)}
              className={cn("rounded-2xl border p-4 text-left transition-all", lib === l.id ? "border-iris-300 bg-white shadow-[0_14px_30px_-22px_rgba(69,55,184,.7)] ring-2 ring-iris-100" : "border-border bg-white/70 hover:bg-white")}>
              <div className="flex items-center gap-2 text-[14.5px] font-semibold text-ink-900"><BookOpen className="size-4 text-iris-500" />{l.short}</div>
              <div className="mt-1 text-[12px] text-ink-400">{l.fictional ? "Fictional test library" : `${l.country} · ${l.pages} help passages`}</div>
            </button>
          ))}
        </div>

        {/* question box */}
        <form onSubmit={(e) => { e.preventDefault(); ask(question); }} className="surface mt-4 flex items-center gap-2 p-2 pl-4">
          <Search className="size-5 shrink-0 text-ink-400" />
          <input value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={500}
            placeholder={`Ask ${library?.short ?? "the library"} a question…`} aria-label="Your question"
            className="h-12 min-w-0 flex-1 bg-transparent text-[16px] outline-none placeholder:text-ink-400" />
          <button type="submit" disabled={busy || !question.trim()} className="btn-pill btn-brand h-11 disabled:opacity-60">
            <span>{busy ? "Asking…" : "Ask"}</span><span className="disc"><ArrowRight className="size-4" /></span>
          </button>
        </form>
        <div className="mt-3 flex flex-wrap gap-1.5">
          {(library?.examples ?? []).map((q) => (
            <button key={q} onClick={() => { setQuestion(q); ask(q); }}
              className="rounded-full border border-border bg-white/80 px-3 py-1 text-[12.5px] text-ink-600 transition-colors hover:border-iris-300 hover:bg-iris-50 hover:text-iris-700">
              {q}
            </button>
          ))}
        </div>

        {/* answer */}
        {id && (
          <section className="surface mt-7 p-6 sm:p-8" aria-label="Answer">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="text-[12px] font-semibold tracking-[.12em] text-ink-400 uppercase">{library?.name ?? lib}</div>
                <h2 className="mt-1 text-[21px] font-medium tracking-tight">{asked}</h2>
              </div>
              {final && final.outcome === "answer" && <ConfidenceChip level={final.confidence} />}
            </div>
            <div className="mt-4"><ProgressSteps state={state} /></div>

            <div className="mt-6 rounded-2xl bg-[#fcfbff] p-5 ring-1 ring-[#efedff]">
              {!text && running && <p className="text-[15px] text-ink-400">Reading {library?.short}&apos;s pages…</p>}
              {text && <AnswerText text={text} citations={final?.citations ?? []} streaming={running && !final} />}
              {final && final.outcome === "answer" && (
                <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-[#efedff] pt-3">
                  <CheckedBadge state={state} />
                  {state.totals && <span className="text-[12.5px] text-ink-400">{state.totals.calls} AI calls · {usd(state.totals.cost_usd)}</span>}
                </div>
              )}
              <MemoryNote state={state} />
              {final?.handoff_offered && (
                <div className="mt-4 flex flex-wrap items-center gap-3 rounded-xl border border-[#fde8c8] bg-[#fff7ec] p-3.5">
                  <HandHelping className="size-5 text-amber" />
                  <p className="flex-1 text-[14px] text-ink-700">A librarian can answer this. Carrel will draft a reply for them to check. Nothing is sent without a person.</p>
                  <button onClick={handoff} className="btn-pill btn-primary h-10 text-[13px]"><span>Pass to a librarian</span></button>
                </div>
              )}
              {state.status === "failed" && <p className="mt-3 text-[13px] text-rose">Something went wrong. Please try again.</p>}
            </div>

            <SourceCards citations={final?.citations ?? []} />

            {final && (
              <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
                <div className="flex flex-wrap items-center gap-1.5 text-[13px] text-ink-600">
                  <span className="mr-1">Same question, another library:</span>
                  {others.map((l) => (
                    <button key={l.id} onClick={() => ask(asked, l.id)} className="chip chip-ink normal-case tracking-normal hover:bg-iris-50">{l.short}</button>
                  ))}
                </div>
                <Link href={`/ask/${id}`} className="inline-flex items-center gap-1.5 text-[13.5px] font-medium text-iris-600 hover:underline">
                  <Microscope className="size-4" /> See how this answer was made
                </Link>
              </div>
            )}
          </section>
        )}
      </main>
      <Footer />
    </div>
  );
}
