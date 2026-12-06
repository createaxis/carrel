import type { GapCluster, Meta, ModelCall, Quality, QuestionRow, Span, Totals } from "./types";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8001").replace(/\/$/, "");
export const DEMO_KEY = process.env.NEXT_PUBLIC_DEMO_KEY ?? "demo-operator";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function req<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", "X-API-Key": DEMO_KEY, ...(init.headers ?? {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail ?? detail; } catch { /* not json */ }
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return res.json() as Promise<T>;
}

const post = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });

export const api = {
  meta: () => req<Meta>("/api/v1/meta"),
  ask: (question: string, library: string, thread_id = "") => req<{ question_id: string }>("/api/v1/ask", post({ question, library, thread_id })),
  question: (id: string) => req<QuestionRow>(`/api/v1/ask/${id}`),
  calls: (id: string) => req<{ totals: Totals; calls: ModelCall[] }>(`/api/v1/ask/${id}/calls`),
  call: (id: string, callId: string) =>
    req<ModelCall & { request: { role: string; content: string }[] }>(`/api/v1/ask/${id}/calls/${callId}`),
  trace: (id: string) => req<Span[]>(`/api/v1/ask/${id}/trace`),
  questions: (channel?: string) => req<QuestionRow[]>(`/api/v1/questions${channel ? `?channel=${channel}` : ""}`),
  handoff: (question_id: string) => req<{ desk_id: string }>("/api/v1/handoff", post({ question_id })),
  desk: () => req<QuestionRow[]>("/api/v1/desk"),
  decide: (id: string, action: "approve" | "discard", reply?: string) =>
    req<{ status: string }>(`/api/v1/desk/${id}/decision`, post({ action, reply })),
  gaps: () => req<{ clusters: GapCluster[]; published: { id: string; title: string; library: string }[] }>("/api/v1/gaps"),
  suggest: (c: GapCluster) => req<GapCluster["suggestion"]>("/api/v1/gaps/suggest",
    post({ cluster_key: c.cluster_key, library: c.library, questions: c.questions })),
  gapDecide: (id: string, action: "approve" | "discard") => req<unknown>(`/api/v1/gaps/${id}/decision`, post({ action })),
  quality: () => req<Quality>("/api/v1/quality"),
  runQuality: () => req<{ status: string }>("/api/v1/quality/run", { method: "POST" }),
  eventsUrl: (id: string) => `${API_URL}/api/v1/ask/${id}/events?api_key=${encodeURIComponent(DEMO_KEY)}`,
};
