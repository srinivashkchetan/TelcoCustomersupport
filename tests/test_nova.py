"""Tests for Nova Assist's offline (no-API-key) behaviour.

Runs under pytest, or standalone: `python tests/test_nova.py`.
These cover the grounding-critical decision paths from the PRD without needing
the Claude API, by exercising the deterministic extractive fallback.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from novacell_assistant.assistant import Assistant, Session
from novacell_assistant.boundary import detect_personal_request, redact_pii, wants_human
from novacell_assistant.config import load_settings
from novacell_assistant.models import ResponseKind
from novacell_assistant.retriever import Retriever

_ASSISTANT = Assistant(load_settings())


def _ask(query: str):
    return _ASSISTANT.handle(Session(), query)


# --- Retrieval (FR-2.1) --------------------------------------------------- #
def test_retrieval_finds_on_topic_source():
    r = Retriever.from_settings(load_settings())
    hits = r.retrieve("eSIM won't activate", top_k=3)
    assert hits, "expected at least one hit"
    assert any("activat" in h.document.title.lower() for h in hits)


def test_retrieval_empty_for_out_of_scope():
    r = Retriever.from_settings(load_settings())
    assert r.retrieve("capital of France", top_k=3) == []


# --- Boundary precision (FR-6) -------------------------------------------- #
def test_boundary_catches_personal_queries():
    for q in ["What's my current balance?", "how much data do I have left",
              "why is my bill higher this month", "what plan am I on"]:
        assert detect_personal_request(q).is_personal, q


def test_boundary_allows_general_tier1_questions():
    for q in ["my data is slow", "How do I change my plan in the app?",
              "What is a pro-rata charge on my bill?",
              "How do I turn on roaming before I travel?"]:
        assert not detect_personal_request(q).is_personal, q


# --- End-to-end decision flow --------------------------------------------- #
def test_answers_grounded_question_with_attribution():
    r = _ask("My eSIM won't activate after install")
    assert r.kind == ResponseKind.ANSWER
    assert r.sources, "a grounded answer must cite a source (FR-2.4)"


def test_abstains_on_out_of_scope():
    r = _ask("What is the capital of France?")
    assert r.kind == ResponseKind.ABSTAIN
    assert not r.sources


def test_boundary_request_is_declined_and_routed():
    r = _ask("What's my current balance?")
    assert r.kind == ResponseKind.BOUNDARY
    assert r.escalated and r.escalation is not None


def test_explicit_human_request_escalates_with_context():
    r = _ask("I want to talk to a human")
    assert r.kind == ResponseKind.ESCALATION
    assert r.escalation and "live chat" in r.escalation.channel


def test_repeated_abstention_triggers_escalation():
    s = Session()
    _ASSISTANT.handle(s, "asdf qwerty zxcv")   # abstain 1
    _ASSISTANT.handle(s, "blah blah nonsense")  # abstain 2
    r = _ASSISTANT.handle(s, "still nonsense")  # failures >= 2 -> escalate
    assert r.kind == ResponseKind.ESCALATION


def test_never_answers_without_a_source():
    # Every delivered answer must trace to a source (the hallucination guard).
    for q in ["My calls keep failing on Wi-Fi calling", "how do I activate 4G"]:
        r = _ask(q)
        if r.kind == ResponseKind.ANSWER:
            assert r.sources, f"answer to {q!r} had no source"


# --- PII / guardrails (FR-6.3, §5.3) -------------------------------------- #
def test_pii_is_redacted():
    out = redact_pii("reach me at a@b.com, card 4111 1111 1111 1111, id 998877665")
    assert "a@b.com" not in out and "4111" not in out and "998877665" not in out


def test_wants_human_detection():
    assert wants_human("can I speak to a real person")
    assert not wants_human("how do I speak to set up voicemail")


# --- Streaming (FR-1.4) --------------------------------------------------- #
def _collect_stream(query: str):
    events = list(_ASSISTANT.stream(Session(), query))
    kinds = {e["type"] for e in events}
    tokens = "".join(e["text"] for e in events if e["type"] == "token")
    done = next(e for e in events if e["type"] == "done")
    return kinds, tokens, done


def test_stream_emits_meta_tokens_done():
    kinds, tokens, done = _collect_stream("My eSIM won't activate after install")
    assert {"meta", "token", "done"} <= kinds
    assert tokens.strip()
    assert done["kind"] == "answer" and done["sources"]


def test_stream_abstains_without_leaking_sentinel():
    kinds, tokens, done = _collect_stream("What is the capital of France?")
    assert done["kind"] == "abstain"
    assert "INSUFFICIENT_CONTEXT" not in tokens  # sentinel never reaches the user


def test_stream_boundary_is_terminal_and_routed():
    _, tokens, done = _collect_stream("What's my current balance?")
    assert done["kind"] == "boundary"
    assert done["escalation"] is not None
    # The exact decline wording is data-dependent: the boundary handler offers a
    # grounded general explanation when the corpus has one (FR-6.4), otherwise a
    # templated line. The stable invariant is that it always offers a route to a
    # human (assistant.py: "...I can connect you to {support_channel}").
    assert tokens.strip()
    assert "connect you to" in tokens.lower()


def _run_standalone() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failures = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except AssertionError as e:
            failures += 1
            print(f"FAIL  {t.__name__}: {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_run_standalone())
