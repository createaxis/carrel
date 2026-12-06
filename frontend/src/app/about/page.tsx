"use client";

import { ExternalLink, Lock, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Footer, Nav } from "@/components/site/brand";
import { api } from "@/lib/api";
import type { Meta } from "@/lib/types";

export default function AboutPage() {
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => { api.meta().then(setMeta).catch(() => {}); }, []);
  return (
    <div className="min-h-dvh pt-3">
      <Nav tone="light" />
      <main className="mx-auto mt-10 max-w-[900px] px-5">
        <div className="eyebrow">Sources &amp; privacy</div>
        <h1 className="mt-2 text-[clamp(32px,4vw,46px)] font-light tracking-[-.03em]">Where answers come from</h1>
        <p className="mt-3 text-[15.5px] leading-relaxed text-ink-600">
          This demo uses a small snapshot of public help pages from a few libraries, collected politely: each site&apos;s robots.txt
          was respected, requests were spaced out, and nothing behind a login was touched. Every answer links back to the original
          page, and the content belongs to each library.
        </p>

        <div className="mt-8 space-y-3">
          {(meta?.libraries ?? []).map((l) => (
            <div key={l.id} className="surface flex flex-wrap items-center justify-between gap-3 p-5">
              <div>
                <div className="text-[16px] font-semibold">{l.name}</div>
                <div className="mt-0.5 text-[13px] text-ink-400">{l.attribution} · {l.pages} passages</div>
              </div>
              {l.homepage && <a href={l.homepage} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 text-[13px] font-medium text-iris-600 hover:underline">Visit help pages <ExternalLink className="size-3.5" /></a>}
            </div>
          ))}
        </div>

        <h2 className="mt-12 text-[24px] font-light tracking-tight">Privacy and safety</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <div className="surface p-5"><Lock className="size-5 text-iris-500" /><div className="mt-2 font-semibold">Personal details removed first</div>
            <p className="mt-1 text-[13.5px] text-ink-600">Names, library card numbers, emails and phone numbers are removed from questions before anything is stored or sent to an AI.</p></div>
          <div className="surface p-5"><ShieldCheck className="size-5 text-mint" /><div className="mt-2 font-semibold">Two AIs from two companies</div>
            <p className="mt-1 text-[13.5px] text-ink-600">{meta ? `${meta.models.writer.model.split(":")[1]} writes; ${meta.models.verifier.model.split(":")[1]} checks every sentence against its source.` : "One AI writes; another, from a different company, checks every sentence."}</p></div>
        </div>
        <p className="mt-6 text-[13px] text-ink-400">Made by CreateAxis Solutions. Source code: <a className="text-iris-600 hover:underline" href="https://github.com/createaxis/carrel">github.com/createaxis/carrel</a>.</p>
      </main>
      <Footer />
    </div>
  );
}
