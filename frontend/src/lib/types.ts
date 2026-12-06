export type ModelInfo = { model: string; vendor: string; live: boolean; note: string };

export type Library = {
  id: string; name: string; short: string; country: string; homepage: string; attribution: string;
  fictional: boolean; pages: number; examples: string[];
};

export type Meta = {
  product: string; harness: string; mode: "live" | "simulated";
  models: { writer: ModelInfo; verifier: ModelInfo; judge: ModelInfo };
  index: { embedder: string; chunks: number; search: string; built_at: string };
  libraries: Library[];
  budgets: { answer_cost_usd: number; answer_tokens: number; daily_cost_usd: number; max_attempts: number; min_strength: number };
  agents: { name: string; title: string; role: string; model_key: string; tools: string[] }[];
  tools: { name: string; description: string; risk: string; min_role: string; requires_approval: boolean }[];
};

export type Citation = { n: number; url: string; question: string; library: string; topic: string; excerpt: string };

export type Outcome = "answer" | "abstain" | "handoff" | "out_of_scope" | "blocked";

export type QuestionRow = {
  id: string; question: string; library: string; channel: "patron" | "desk"; thread_id: string; parent_id: string | null;
  status: string; outcome: Outcome | null; created_at: number; updated_at: number; answer: string | null;
  summary: {
    calls?: number; cost_usd?: number; input_tokens?: number; output_tokens?: number; by_vendor?: Record<string, number>;
    outcome?: Outcome; confidence?: string; attempts?: number; strength?: number; supported?: number; sentences?: number;
    citations?: Citation[]; verifier?: string; decision?: { action: string; by: string; edited: boolean; sent?: boolean } | null;
  };
};

export type ManifestItem = {
  chunk_id: string; url?: string; question?: string; topic?: string; included: boolean; reason: string; n?: number;
  fused?: number; cosine?: number; coverage?: number; matched?: string[]; trusted?: boolean; tokens?: number;
};

export type Verdict = { index: number; verdict: "supported" | "partly" | "unsupported"; note: string };

export type ModelCall = {
  id: string; agent: string; purpose: string; model: string; vendor: string; live: boolean; input_tokens: number;
  output_tokens: number; cost_usd: number; latency_ms: number; response: string; ts: number;
};

export type Totals = { calls: number; input_tokens: number; output_tokens: number; cost_usd: number; by_vendor: Record<string, number> };

export type Span = { span_id: string; parent_id: string | null; name: string; kind: string; start_ms: number; end_ms: number; attributes: Record<string, unknown> };

export type RunEvent = { type: string; seq?: number; ts?: number; [k: string]: unknown };

export type EvalResult = {
  id: string; group: string; library: string; question: string; expect: string; outcome: string | null; answer?: string;
  citations?: string[]; confidence?: string; checks: { name: string; ok: boolean; detail: string }[];
  judge?: { score: number; reasoning: string }; score: number; passed: boolean; cost_usd: number; calls: number; latency_s: number; error?: string;
};

export type Quality = {
  ran_at?: number; mode?: string; skipped?: string[]; cases?: number; passed?: number; pass_rate?: number; gate?: number;
  gate_passed?: boolean; hard_groups_ok?: boolean; groups?: Record<string, { cases: number; passed: number }>;
  avg_score?: number; total_cost_usd?: number; avg_cost_usd?: number; avg_latency_s?: number; results: EvalResult[]; running?: boolean;
};

export type GapCluster = {
  library: string; count: number; questions: string[]; ids: string[]; topic: string; cluster_key: string;
  suggestion: { id: string; title: string; draft_answer: string; why: string; status: string } | null;
};
