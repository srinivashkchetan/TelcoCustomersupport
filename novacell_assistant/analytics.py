"""Observability: interaction logging and per-answer feedback (FR-7.3, FR-7.4).

Logs are append-only JSONL so they're easy to tail, sample for the hallucination
audit (§5.1/§6), and aggregate into the Ops dashboard (FR-7.5). All free text is
PII-redacted before it is written (§5.3).
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from .boundary import redact_pii

_LOCK = threading.Lock()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


class AnalyticsLog:
    def __init__(self, log_dir: Path):
        self.interactions_path = log_dir / "interactions.jsonl"
        self.feedback_path = log_dir / "feedback.jsonl"

    def log_interaction(
        self,
        *,
        session_id: str,
        turn_id: str,
        question: str,
        kind: str,
        confidence: float,
        retrieved: list[tuple[str, float]],
        cited_source_ids: list[str],
        escalated: bool,
        boundary: bool,
        answer: str,
    ) -> None:
        _append(
            self.interactions_path,
            {
                "ts": _now(),
                "session_id": session_id,
                "turn_id": turn_id,
                "question": redact_pii(question),
                "kind": kind,
                "confidence": round(confidence, 4),
                "retrieved": [{"id": sid, "score": round(sc, 4)} for sid, sc in retrieved],
                "cited_source_ids": cited_source_ids,
                "escalated": escalated,
                "boundary": boundary,
                "answer": redact_pii(answer),
            },
        )

    def log_feedback(
        self, *, session_id: str, turn_id: str, helpful: bool, comment: str = ""
    ) -> None:
        _append(
            self.feedback_path,
            {
                "ts": _now(),
                "session_id": session_id,
                "turn_id": turn_id,
                "helpful": helpful,
                "comment": redact_pii(comment) if comment else "",
            },
        )
