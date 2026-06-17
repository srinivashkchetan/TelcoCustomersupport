"""Boundary detection and PII handling (FR-6, FR-7.3).

v1 has no live billing/CRM access, so it must *recognise* — not attempt —
requests for personalised account data and route them, while still offering the
general grounded explanation where one exists (Appendix B).

It must also never store or echo sensitive PII, so we redact it from anything
that gets logged (§5.3).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# --------------------------------------------------------------------------- #
# Personalised-data intent detection (FR-6.1)
# --------------------------------------------------------------------------- #
# These match first-person references to account-specific data. The aim is high
# recall on the obvious cases ("my balance", "how much do I owe") while leaving
# general questions ("what is a pro-rata charge?") to be answered normally.
_PERSONAL_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("balance", re.compile(r"\bmy\s+(?:current\s+)?balance\b", re.I)),
    ("balance", re.compile(r"\bhow much (?:do|have) i (?:owe|got left|paid)\b", re.I)),
    ("data usage", re.compile(r"\bmy\s+(?:data|usage|allowance|gb)\b", re.I)),
    ("data usage", re.compile(r"\bhow much data (?:do|have) i\b", re.I)),
    ("bill", re.compile(r"\bmy\s+(?:bill|invoice|charges?|statement)\b", re.I)),
    ("bill", re.compile(r"\bwhy (?:is|was) my bill\b", re.I)),
    ("plan", re.compile(r"\bmy\s+(?:current\s+)?(?:plan|tariff|contract|subscription)\b", re.I)),
    ("account", re.compile(r"\bmy\s+account\b", re.I)),
    ("payment", re.compile(r"\b(?:my|last)\s+payment\b", re.I)),
    ("phone number", re.compile(r"\bmy\s+(?:phone\s+)?number\b", re.I)),
]


@dataclass
class BoundaryResult:
    is_personal: bool
    topic: str = ""  # e.g. "balance", "bill"


def detect_personal_request(text: str) -> BoundaryResult:
    """Detect a request for personalised/account-specific data."""
    for topic, pattern in _PERSONAL_PATTERNS:
        if pattern.search(text):
            return BoundaryResult(is_personal=True, topic=topic)
    return BoundaryResult(is_personal=False)


# --------------------------------------------------------------------------- #
# Explicit human / frustration signals (FR-5.1, FR-5.2)
# --------------------------------------------------------------------------- #
_HUMAN_REQUEST = re.compile(
    r"\b(speak|talk|chat|connect)\b.{0,20}\b(human|agent|person|representative|someone|advisor)\b"
    r"|\b(real|live)\s+(person|agent|human)\b"
    r"|\bcustomer service\b",
    re.I,
)
_FRUSTRATION = re.compile(
    r"\b(useless|stupid|terrible|awful|ridiculous|frustrat\w*|not helping|"
    r"this (?:isn'?t|is not) (?:helping|working)|waste of (?:my )?time|"
    r"hate this|sick of|fed up)\b",
    re.I,
)


def wants_human(text: str) -> bool:
    return bool(_HUMAN_REQUEST.search(text))


def is_frustrated(text: str) -> bool:
    return bool(_FRUSTRATION.search(text))


# --------------------------------------------------------------------------- #
# PII redaction for logs (FR-6.3, §5.3)
# --------------------------------------------------------------------------- #
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
# 13-19 digit runs (allowing spaces/dashes) -> likely a card number.
_CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
# Long bare digit runs -> account numbers / phone numbers.
_LONGNUM_RE = re.compile(r"\b\d{7,}\b")


def redact_pii(text: str) -> str:
    """Redact emails, card-like and long numeric strings before logging."""
    text = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = _CARD_RE.sub("[REDACTED_CARD]", text)
    text = _LONGNUM_RE.sub("[REDACTED_NUMBER]", text)
    return text
