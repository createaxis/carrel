"""Prometheus metrics (Observability): scraped at /metrics."""
from prometheus_client import Counter, Gauge, Histogram

RUNS = Counter("carrel_questions_total", "Questions by final status", ["status"])
ACTIVE_RUNS = Gauge("carrel_active_questions", "Questions currently being answered")
NODE_LATENCY = Histogram("carrel_node_seconds", "Pipeline step latency", ["node"], buckets=(.05, .1, .25, .5, 1, 2, 5, 10, 30))
TOOL_CALLS = Counter("carrel_tool_calls_total", "Tool calls", ["tool", "outcome"])
LLM_TOKENS = Counter("carrel_llm_tokens_total", "LLM tokens", ["model", "direction"])
LLM_COST = Counter("carrel_llm_cost_usd_total", "Estimated LLM spend (USD)", ["model"])
GUARDRAIL_BLOCKS = Counter("carrel_guardrail_events_total", "Guardrail interventions", ["stage", "rule"])
APPROVALS = Counter("carrel_approvals_total", "Librarian decisions on drafts", ["decision"])
OUTCOMES = Counter("carrel_outcomes_total", "How questions ended", ["channel", "outcome"])
VERDICTS = Counter("carrel_verifier_verdicts_total", "Verifier verdicts per sentence", ["verdict"])
STRENGTH = Histogram("carrel_retrieval_strength", "Retrieval strength (0-1)", buckets=(.1, .2, .3, .4, .5, .6, .7, .8, .9, 1))
