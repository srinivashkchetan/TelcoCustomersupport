"""NovaCell AI Self-Serve Support Assistant ("Nova Assist").

A retrieval-grounded Tier-1 support assistant that answers customer questions
using only NovaCell's verified sources (FAQ, resolved tickets, PDF guides),
abstains when unsure, recognises out-of-scope personalised-data requests, and
escalates gracefully to a human.

See the NovaCell PRD for the full requirements this implementation maps to.
"""

from .config import Settings, load_settings
from .models import Document, RetrievedSource, AssistantResponse, Escalation

__all__ = [
    "Settings",
    "load_settings",
    "Document",
    "RetrievedSource",
    "AssistantResponse",
    "Escalation",
]

__version__ = "1.0.0"
