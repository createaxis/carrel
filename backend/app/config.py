"""Runtime configuration. Every knob is an environment variable (12-factor), prefix CARREL_."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PLACEHOLDER_ADMIN_KEYS = {"dev-admin", "change-me-admin", "admin", "change-me-to-a-long-random-admin-key"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="CARREL_", extra="ignore")

    env: Literal["dev", "test", "prod"] = "dev"
    service_name: str = "carrel"

    # --- Models: one writer, one independent verifier from a different vendor -----------------------------------
    llm_mode: Literal["live", "simulated", "auto"] = "auto"
    writer_model: str = "anthropic:claude-sonnet-5-5"     # writes answers and librarian drafts (Harness: Writer)
    verifier_model: str = "openai:gpt-5.5"                # checks each sentence against its sources
    judge_model: str = "openai:gpt-5.5"                   # grades the evaluation set
    embedding_model: str = "openai:text-embedding-3-small"
    temperature: float | None = None                      # None = provider default (required by current frontier models)

    # --- Loop & retrieval -------------------------------------------------------------------------------------
    max_attempts: int = 2               # draft → verify → (one retry with a rewritten query) → else abstain
    retrieve_k: int = 6                 # passages offered to the writer
    context_token_budget: int = 3_000
    min_strength: float = 0.4           # retrieval strength (0..1) below which we abstain without drafting
    supported_ratio_to_answer: float = 1.0  # share of sentences the verifier must support

    # --- Budgets ----------------------------------------------------------------------------------------------
    answer_token_budget: int = 40_000
    answer_cost_budget_usd: float = 0.05
    daily_cost_budget_usd: float = 5.0
    max_active: int = 6
    ask_timeout_s: int = 3_600          # unreviewed desk drafts are discarded after this (Ask policy)

    # --- Persistence ------------------------------------------------------------------------------------------
    database_url: str = "sqlite+aiosqlite:///./carrel.db"

    # --- Security ---------------------------------------------------------------------------------------------
    api_keys: str = "demo-viewer:viewer,demo-operator:operator,dev-admin:admin"
    cors_origins: str = "http://localhost:3000"
    rate_limit_per_minute: int = 30

    # --- Observability ----------------------------------------------------------------------------------------
    otlp_endpoint: str | None = Field(default=None, description="OTLP/HTTP traces endpoint")
    otlp_headers: str | None = None
    log_level: str = "INFO"

    @property
    def key_roles(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for pair in filter(None, (p.strip() for p in self.api_keys.split(","))):
            key, _, role = pair.partition(":")
            role = role or "viewer"
            # Fail safe: in prod, a well-known placeholder can never hold admin rights.
            if self.env == "prod" and role == "admin" and (key in PLACEHOLDER_ADMIN_KEYS or len(key) < 24):
                continue
            out[key] = role
        return out

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # compatibility names used by shared runtime code
    @property
    def run_token_budget(self) -> int:
        return self.answer_token_budget

    @property
    def run_cost_budget_usd(self) -> float:
        return self.answer_cost_budget_usd

    @property
    def max_active_runs(self) -> int:
        return self.max_active


@lru_cache
def get_settings() -> Settings:
    return Settings()
