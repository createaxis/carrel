"""Patron privacy (Guardrails): redact personal details from questions before any model call, log or database write.

Library pages are institutional content, so their contact emails and phone numbers are kept: patrons need them.
Only what the *patron* types is redacted.
"""
from __future__ import annotations

import re

from app.security.guardrails import Finding, GuardResult, check_input, redact

# "my name is Jane Doe", "I'm Jane Doe", "this is Jane": capitalised words after an introduction
_NAME = re.compile(r"\b((?i:my name is|i am|i'm|i’m|this is|name:))\s+((?:[A-Z][a-z'’-]+)(?:\s+[A-Z][a-z'’-]+){0,2})")
# library card / student ID numbers: digits near "card", "barcode", "ID", or a bare 14-digit library barcode
_CARD_NEAR = re.compile(r"\b(card|barcode|patron id|student id|id number|library id|id)\b[^\d\n]{0,20}((?:\d[\s-]?){6,16}\d)", re.I)
_BARCODE = re.compile(r"(?<!\d)2\d{13}(?!\d)")


def redact_patron(text: str) -> tuple[str, list[Finding]]:
    findings: list[Finding] = []

    def name_repl(m: re.Match[str]) -> str:
        findings.append(Finding("pii.name", "warn", "name redacted"))
        return f"{m.group(1)} [NAME]"

    def card_repl(m: re.Match[str]) -> str:
        findings.append(Finding("pii.library_card", "warn", "library card number redacted"))
        return m.group(0).replace(m.group(2), "[CARD]")

    text = _NAME.sub(name_repl, text)
    text = _CARD_NEAR.sub(card_repl, text)
    if _BARCODE.search(text):
        findings.append(Finding("pii.library_card", "warn", "library barcode redacted"))
        text = _BARCODE.sub("[CARD]", text)
    text, more = redact(text)  # emails, phones, payment cards (Luhn), secrets
    return text, findings + more


def screen_question(question: str) -> GuardResult:
    """Attack and policy screening plus patron redaction. Blocks before any model sees the text."""
    g = check_input(question, max_chars=1_000)
    clean, findings = redact_patron(question)
    # keep check_input's block/warn findings, but use our redaction (which includes names and card numbers)
    keep = [f for f in g.findings if not f.rule.startswith("pii.")]
    return GuardResult(g.allowed, clean, keep + findings)
