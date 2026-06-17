"""Runtime configuration for Nova Assist.

Thresholds here are the operational knobs the PRD says Ops/PM should be able to
tune without an engineering release (FR-4.4). They are read from environment
variables so they can be changed per-deployment; in a real system these would be
backed by the Ops console.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# Resolve the repo root (parent of this package) so the bundled data/ folder is
# found regardless of the current working directory.
_PKG_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _PKG_DIR.parent


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass
class Settings:
    """All tunable settings for the assistant."""

    # --- Model / generation (FR-2) ---
    # Default to the most capable Claude model per project guidance.
    model: str = os.environ.get("NOVA_MODEL", "claude-opus-4-8")
    max_tokens: int = _env_int("NOVA_MAX_TOKENS", 1024)
    # "low" effort keeps Tier-1 answers fast (NFR latency target ~6s p95, §5.2).
    effort: str = os.environ.get("NOVA_EFFORT", "low")

    # --- Retrieval (FR-2.1) ---
    top_k: int = _env_int("NOVA_TOP_K", 5)
    # Minimum cosine score for a passage to be considered relevant at all.
    # Below this floor for the best passage, we abstain without calling the model.
    min_retrieval_score: float = _env_float("NOVA_MIN_RETRIEVAL_SCORE", 0.06)

    # --- Confidence / abstention (FR-4) ---
    # The retrieval score at/above which we are comfortable the corpus likely
    # contains an answer. Used only for the confidence label and logging; the
    # authoritative abstention signal is the model's groundedness flag (FR-4.1).
    confident_retrieval_score: float = _env_float("NOVA_CONFIDENT_SCORE", 0.18)

    # --- Escalation (FR-5) ---
    # Proactively escalate after this many consecutive unhelpful turns (FR-5.2,
    # Appendix A: "Two or more consecutive failed attempts").
    max_consecutive_failures: int = _env_int("NOVA_MAX_FAILURES", 2)
    support_channel: str = os.environ.get("NOVA_SUPPORT_CHANNEL", "live chat in the MyTelecom app")
    support_hours: str = os.environ.get("NOVA_SUPPORT_HOURS", "8am-10pm daily")

    # --- Data sources (FR-3.1) ---
    data_dir: Path = field(default_factory=lambda: Path(os.environ.get("NOVA_DATA_DIR", str(_REPO_ROOT / "data"))))
    faq_csv: str = "faq.csv"
    tickets_db: str = "tickets.db"
    guide_pdf: str = "telecom_guide.pdf"

    # --- Observability (FR-7.4) ---
    log_dir: Path = field(default_factory=lambda: Path(os.environ.get("NOVA_LOG_DIR", str(_REPO_ROOT / "logs"))))

    @property
    def faq_path(self) -> Path:
        return self.data_dir / self.faq_csv

    @property
    def tickets_path(self) -> Path:
        return self.data_dir / self.tickets_db

    @property
    def guide_path(self) -> Path:
        return self.data_dir / self.guide_pdf

    @property
    def has_api_key(self) -> bool:
        return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))


def load_settings() -> Settings:
    """Build a Settings instance from the environment."""
    return Settings()
