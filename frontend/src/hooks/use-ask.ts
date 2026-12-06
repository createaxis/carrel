"use client";

import { useEffect, useReducer } from "react";
import { api } from "@/lib/api";
import type { Citation, ManifestItem, ModelCall, Outcome, RunEvent, Span, Totals, Verdict } from "@/lib/types";

export const STEPS = ["guard", "recall", "route", "retrieve", "draft", "verify", "decide", "finalize"] as const;
export type Step = (typeof STEPS)[number] | "review";
export const STEP_LABEL: Record<Step, string> = {
  guard: "Protect privacy", recall: "Check memory", route: "Understand", retrieve: "Find pages", draft: "Write",
  verify: "Second-AI check", decide: "Decide", finalize: "Answer", review: "Librarian review",
};

export type Retrieval = { attempt: number; query: string; mode: string; strength: number; manifest: ManifestItem[] };

export type AskState = {
  id: string | null;
  status: "idle" | "running" | "done" | "failed" | "needs_review";
  steps: Partial<Record<Step, "active" | "done">>;
  guard: { allowed: boolean; redacted: boolean; findings: { rule: string; detail: string }[] } | null;
  memory: { history: number; approved_reply: { question: string; similarity: number } | null } | null;
  route: { route: string; reason: string; search_query: string } | null;
  retrievals: Retrieval[];
  draft: { skipped: boolean; reason?: string; sentences?: { text: string; citations: number[] }[]; note?: string } | null;
  verify: { verifier: string; verdicts: Verdict[]; summary?: string } | null;
  decisions: { decision: string; attempt: number; supported: number; total: number }[];
  streamed: string;
  final: { outcome: Outcome; answer: string; citations: Citation[]; confidence: string; handoff_offered: boolean } | null;
  review: { draft: string; citations: Citation[]; note: string } | null;
  reviewed: { action: string; by: string; edited: boolean; sent?: boolean } | null;
  totals: Totals | null;
  calls: ModelCall[];
  spans: Span[];
  error: string | null;
};

const initial = (id: string | null): AskState => ({
  id, status: id ? "running" : "idle", steps: {}, guard: null, memory: null, route: null, retrievals: [], draft: null, verify: null,
  decisions: [], streamed: "", final: null, review: null, reviewed: null, totals: null, calls: [], spans: [], error: null,
});

type Action = { type: "reset"; id: string | null } | { type: "event"; e: RunEvent };

function reducer(s: AskState, a: Action): AskState {
  if (a.type === "reset") return initial(a.id);
  const e = a.e as RunEvent & Record<string, never>;
  switch (e.type) {
    case "run_start": case "run_resume":
      return { ...s, status: "running" };
    case "node_start":
      return { ...s, steps: { ...s.steps, [e.node]: "active" } };
    case "node_end":
      return { ...s, steps: { ...s.steps, [e.node]: "done" } };
    case "guard":
      return { ...s, guard: { allowed: e.allowed, redacted: e.redacted, findings: e.findings ?? [] } };
    case "memory":
      return { ...s, memory: { history: e.history, approved_reply: e.approved_reply } };
    case "route":
      return { ...s, route: { route: e.route, reason: e.reason, search_query: e.search_query } };
    case "retrieval":
      return { ...s, retrievals: [...s.retrievals, { attempt: e.attempt, query: e.query, mode: e.mode, strength: e.strength, manifest: e.manifest ?? [] }] };
    case "draft":
      return { ...s, draft: { skipped: e.skipped, reason: e.reason, sentences: e.sentences, note: e.note } };
    case "verify":
      return { ...s, verify: { verifier: e.verifier, verdicts: e.verdicts ?? [], summary: e.summary } };
    case "decide":
      return { ...s, decisions: [...s.decisions, { decision: e.decision, attempt: e.attempt, supported: e.supported, total: e.total }] };
    case "token":
      return { ...s, streamed: s.streamed + String(e.text) };
    case "answer":
      return { ...s, final: { outcome: e.outcome, answer: e.answer, citations: e.citations ?? [], confidence: e.confidence, handoff_offered: e.handoff_offered } };
    case "model_call":
      return { ...s, calls: [...s.calls, e.call as unknown as ModelCall], totals: e.totals as unknown as Totals };
    case "span":
      return { ...s, spans: [...s.spans, e.span as unknown as Span] };
    case "review_required":
      return { ...s, status: "needs_review", review: { draft: e.draft, citations: e.citations ?? [], note: e.note }, steps: { ...s.steps, review: "active" } };
    case "paused":
      return { ...s, status: "needs_review" };
    case "reviewed":
      return { ...s, reviewed: { action: e.action, by: e.by, edited: e.edited, sent: e.sent }, steps: { ...s.steps, review: "done" } };
    case "run_end":
      return { ...s, status: e.status === "failed" ? "failed" : e.status === "needs_review" ? "needs_review" : "done", error: (e.error as string) ?? null };
    default:
      return s;
  }
}

/** Subscribes to one question's event stream (live, or a replay of a finished one). */
export function useAsk(id: string | null) {
  const [state, dispatch] = useReducer(reducer, initial(id));
  useEffect(() => {
    dispatch({ type: "reset", id });
    if (!id) return;
    const es = new EventSource(api.eventsUrl(id));
    es.onmessage = (m) => {
      try {
        const e = JSON.parse(m.data) as RunEvent;
        dispatch({ type: "event", e });
        if (e.type === "run_end" || e.type === "paused") es.close();
      } catch { /* ignore malformed */ }
    };
    es.onerror = () => { /* EventSource retries on its own with Last-Event-ID */ };
    return () => es.close();
  }, [id]);
  return state;
}
