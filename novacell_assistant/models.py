"""Core data structures shared across the assistant."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class SourceType(str, Enum):
    FAQ = "faq"
    TICKET = "ticket"
    GUIDE = "guide"


@dataclass(frozen=True)
class Document:
    """A single retrievable, attributable passage from a NovaCell source.

    Every answer must trace back to one or more of these (FR-2.4).
    """

    id: str  # stable citation id, e.g. "FAQ-3", "TK-014", "GUIDE-p2-1"
    source_type: SourceType
    title: str  # short human label, e.g. "FAQ: Why is my mobile internet slow?"
    text: str  # the content the model is allowed to ground on
    category: str = "general"
    citation: str = ""  # how to display the source to the user, e.g. "NovaCell FAQ"

    def for_prompt(self) -> str:
        """Render this document for inclusion in the model's <sources> block."""
        return f"[{self.id}] ({self.citation}; category={self.category})\n{self.text}"


@dataclass
class RetrievedSource:
    document: Document
    score: float


@dataclass
class Escalation:
    """The context packet handed to a human on escalation (FR-5.3)."""

    reason: str
    detected_topic: str
    steps_tried: list[str]
    transcript: list[dict]  # [{"role": ..., "content": ...}, ...]
    channel: str
    hours: str

    def summary(self) -> str:
        tried = "\n".join(f"  - {s}" for s in self.steps_tried) or "  - (none)"
        return (
            f"Reason for handoff: {self.reason}\n"
            f"Detected topic: {self.detected_topic}\n"
            f"Steps already tried with the assistant:\n{tried}\n"
            f"Route to: {self.channel} (available {self.hours})"
        )


class ResponseKind(str, Enum):
    ANSWER = "answer"  # grounded answer delivered
    ABSTAIN = "abstain"  # not confident; offered next steps
    BOUNDARY = "boundary"  # personalised-data request declined + routed
    ESCALATION = "escalation"  # handed to a human


@dataclass
class AssistantResponse:
    text: str
    kind: ResponseKind
    sources: list[Document] = field(default_factory=list)
    confidence: float = 0.0
    escalation: Optional[Escalation] = None

    @property
    def abstained(self) -> bool:
        return self.kind == ResponseKind.ABSTAIN

    @property
    def escalated(self) -> bool:
        return self.escalation is not None
