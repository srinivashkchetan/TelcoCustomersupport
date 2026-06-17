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
# These match first-person *queries about account-specific values* — the data
# v1 cannot see. They are deliberately conservative to avoid catching general
# Tier-1 questions that merely contain "my": "my data is slow" (troubleshooting),
# "how do I change my plan" (how-to), or "what is a pro-rata charge on my bill"
# (definitional) must all fall through and be answered normally.
_PERSONAL_PATTERNS: list[tuple[str, re.Pattern]] = [
    # Balance / money owed
    ("balance", re.compile(r"\bmy\s+(?:current\s+|account\s+)?balance\b", re.I)),
    ("balance", re.compile(r"\bhow much (?:do|have) i (?:owe|paid|got left)\b", re.I)),
    # Data quantity remaining/used (not "my data is slow")
    ("data usage", re.compile(r"\bmy\s+(?:remaining\s+)?(?:data\s+(?:balance|allowance|usage|cap)|usage|allowance)\b", re.I)),
    ("data usage", re.compile(r"\bmy\s+(?:data|gb)\s+(?:left|remaining|balance|usage)\b", re.I)),
    ("data usage", re.compile(r"\bhow much (?:data|gb) (?:do|have) i\b", re.I)),
    ("data usage", re.compile(r"\b(?:how much|what'?s my) data (?:left|remaining)\b", re.I)),
    # Personal bill amount (not "...on my bill" definitional questions)
    ("bill", re.compile(r"\bwhy (?:is|was|did) my bill\b", re.I)),
    ("bill", re.compile(r"\bmy\s+(?:last|latest|this month'?s)\s+bill\b", re.I)),
    ("bill", re.compile(r"\bhow much (?:is|was) my bill\b", re.I)),
    ("bill", re.compile(r"\bmy\s+(?:invoice|statement|bill amount)\b", re.I)),
    ("charges", re.compile(r"\b(?:these|this|the|my)\s+charges?\s+on my\b", re.I)),
    # Which plan the customer is on (not "how do I change my plan")
    ("plan", re.compile(r"\bwhat(?:'?s| is| plan is)\s+my\s+(?:current\s+)?(?:plan|tariff|contract|subscription)\b", re.I)),
    ("plan", re.compile(r"\b(?:which|what)\s+(?:plan|tariff)\s+am i on\b", re.I)),
    ("plan", re.compile(r"\bmy\s+(?:current\s+)?(?:plan|tariff|contract|subscription)\s+(?:details|cost|price|is)\b", re.I)),
    # Account / payment specifics
    ("account", re.compile(r"\b(?:on|in|to)\s+my\s+account\b", re.I)),
    ("payment", re.compile(r"\bmy\s+(?:last|latest|next|recent)\s+payment\b", re.I)),
    ("phone number", re.compile(r"\bwhat(?:'?s| is)\s+my\s+(?:phone\s+)?number\b", re.I)),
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
