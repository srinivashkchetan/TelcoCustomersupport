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


def _load_dotenv(path: Path) -> None:
    """Populate os.environ from a .env file (real env vars take precedence).

    A minimal loader so the documented ".env" workflow works without adding a
    dependency. Lines are KEY=VALUE; blank lines and '#' comments are ignored.
    """
    if not path.exists():
        return
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            # Skip empty values (an "OPENAI_API_KEY=" placeholder must not shadow
            # a real value), and don't clobber the real environment.
            if key and value and key not in os.environ:
                os.environ[key] = value
    except OSError:
        pass


# Load .env before Settings field defaults are evaluated below.
_load_dotenv(_REPO_ROOT / ".env")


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
    # Provider for grounded generation: "auto" prefers OpenAI if OPENAI_API_KEY
    # is set, else Anthropic if ANTHROPIC_API_KEY is set, else the offline
    # extractive fallback. Force one with NOVA_PROVIDER=openai|anthropic|offline.
    provider: str = os.environ.get("NOVA_PROVIDER", "auto").lower()
    # Anthropic (Claude) — default to the most capable model.
    model: str = os.environ.get("NOVA_MODEL", "claude-opus-4-8")
    # OpenAI — fast/cheap default suited to grounded Tier-1 extraction.
    openai_model: str = os.environ.get("NOVA_OPENAI_MODEL", "gpt-4o-mini")
    max_tokens: int = _env_int("NOVA_MAX_TOKENS", 1024)
    # "low" effort keeps Claude Tier-1 answers fast (NFR latency ~6s p95, §5.2).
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

    # --- Front-end / CORS (PRD §9) ---
    # Comma-separated origins allowed to call the API from a browser. The Vite
    # dev server defaults are listed so the bundled web front-end works locally
    # out of the box; tighten this in production via NOVA_CORS_ORIGINS.
    cors_origins: list[str] = field(
        default_factory=lambda: [
            o.strip()
            for o in os.environ.get(
                "NOVA_CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            ).split(",")
            if o.strip()
        ]
    )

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
    def has_anthropic_key(self) -> bool:
        return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))

    @property
    def has_openai_key(self) -> bool:
        return bool(os.environ.get("OPENAI_API_KEY"))

    # Backwards-compatible alias.
    @property
    def has_api_key(self) -> bool:
        return self.has_anthropic_key

    def resolve_provider(self) -> str:
        """Resolve "auto" to a concrete provider based on available keys."""
        if self.provider in {"openai", "anthropic", "offline"}:
            return self.provider
        if self.has_openai_key:
            return "openai"
        if self.has_anthropic_key:
            return "anthropic"
        return "offline"


def load_settings() -> Settings:
    """Build a Settings instance from the environment."""
    return Settings()
