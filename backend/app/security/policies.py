"""Policies (Guardrails & Permissions): ordered Allow / Ask / Forbid rules evaluated before every tool call. First match wins.

  allow  : runs immediately inside the pipeline (reading the library's own pages)
  ask    : staged as a draft; a librarian must approve it (or it's discarded after ask_timeout_s)
  forbid : refused; the refusal is recorded and the pipeline continues safely

Rules are data (editable at runtime by an admin via the API) and every decision is traced with the rule that fired.
"""
from __future__ import annotations

import fnmatch
import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Decision = Literal["allow", "ask", "forbid"]


@dataclass
class Rule:
    id: str
    tool: str                      # glob, e.g. "create_*"
    decision: Decision
    reason: str
    when_args_match: str | None = None   # optional regex over the JSON-encoded arguments
    roles: list[str] = field(default_factory=list)  # empty = any role

    def matches(self, tool: str, args: dict[str, Any], role: str) -> bool:
        if not fnmatch.fnmatch(tool, self.tool):
            return False
        if self.roles and role not in self.roles:
            return False
        if self.when_args_match and not re.search(self.when_args_match, json.dumps(args, default=str), re.I):
            return False
        return True


# An actual credential ("password is ...", "pin: 1234") or a 13-19 digit card number; a question *about* passwords is fine.
CREDENTIALS = r"\b(?:password|passcode|pin)\s*(?:is|:|=)\s*\S+|\b(?:\d[ -]?){13,19}\b"

DEFAULT_RULES: list[Rule] = [
    Rule("forbid-credentials", "*", "forbid", "Never pass on passwords or card numbers", when_args_match=CREDENTIALS),
    Rule("ask-reply", "send_reply", "ask", "Replies leave the library: a librarian approves every one"),
    Rule("ask-faq", "suggest_faq", "ask", "New FAQ content is written and published by librarians"),
    Rule("allow-reads", "*", "allow", "Reading the library's own pages runs freely"),
]


class PolicyEngine:
    def __init__(self, rules: list[Rule] | None = None) -> None:
        self.rules = list(rules or DEFAULT_RULES)

    def evaluate(self, tool: str, args: dict[str, Any], role: str) -> tuple[Decision, Rule]:
        for rule in self.rules:
            if rule.matches(tool, args, role):
                return rule.decision, rule
        return "ask", Rule("default-ask", "*", "ask", "No rule matched: fail safe to Ask")

    def as_list(self) -> list[dict[str, Any]]:
        return [asdict(r) for r in self.rules]

    def replace(self, rules: list[dict[str, Any]]) -> None:
        self.rules = [Rule(**r) for r in rules]


policies = PolicyEngine()
