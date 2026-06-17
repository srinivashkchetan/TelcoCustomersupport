"""The Nova Assist orchestrator.

Per-turn decision flow (maps to the PRD functional requirements):

  1. Explicit "talk to a human" / frustration  -> escalate            (FR-5.1/5.2)
  2. Personalised-data request                 -> boundary handling   (FR-6)
  3. Retrieve from the three sources           -> ranked passages     (FR-2.1)
  4. Nothing relevant retrieved                -> abstain + next steps (FR-4.2/4.3)
  5. Grounded generation                       -> answer or abstain   (FR-2, FR-4)
  6. Repeated failures                         -> proactive escalation (FR-5.2)

A Session holds the multi-turn conversation state (FR-1.2) and the running count
of consecutive unhelpful turns used for the escalation trigger.
"""

from __future__ import annotations

import uuid

from .analytics import AnalyticsLog
from .boundary import detect_personal_request, is_frustrated, wants_human
from .config import Settings
from .generation import SENTINEL, Generator
from .models import (
    AssistantResponse,
    Document,
    Escalation,
    ResponseKind,
    RetrievedSource,
)
from .retriever import Retriever

# The six Tier-1 themes, used to seed starter prompts (FR-1.3).
STARTER_PROMPTS = [
    "My mobile data keeps dropping — how do I fix it?",
    "What is a pro-rata charge on my bill?",
    "My eSIM won't activate after install.",
    "How do I turn on roaming before I travel to Europe?",
    "My calls keep failing on Wi-Fi calling.",
    "How do I change my plan in the app?",
]


class Session:
    """Conversation state for one customer (FR-1.2)."""

    def __init__(self, session_id: str | None = None):
        self.id = session_id or uuid.uuid4().hex[:12]
        # History sent to the model: list of {"role", "content"} text turns.
        self.history: list[dict] = []
        # Human-readable transcript for the escalation packet (FR-5.3).
        self.transcript: list[dict] = []
        self.consecutive_failures = 0
        self.last_turn_id: str | None = None
        self.last_topic = "general"

    def record(self, role: str, content: str) -> None:
        self.history.append({"role": role, "content": content})
        self.transcript.append({"role": role, "content": content})

    def reset(self) -> None:
        """Clear the conversation and start over (FR-1.5)."""
        self.history.clear()
        self.transcript.clear()
        self.consecutive_failures = 0
        self.last_turn_id = None
        self.last_topic = "general"


class Assistant:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.retriever = Retriever.from_settings(self.settings)
        self.generator = Generator(self.settings)
        self.analytics = AnalyticsLog(self.settings.log_dir)

    @property
    def online(self) -> bool:
        return self.generator.online

    @property
    def backend_label(self) -> str:
        return self.generator.backend_label

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def handle(self, session: Session, query: str) -> AssistantResponse:
        query = query.strip()
        turn_id = uuid.uuid4().hex[:8]
        session.last_turn_id = turn_id
        session.record("user", query)

        boundary = detect_personal_request(query)
        sources = self._retrieve(session, query)

        # Everything that can be decided without streaming an LLM answer.
        response = self._pre_llm_decision(session, query, boundary, sources)
        # Otherwise, generate the grounded answer (FR-2).
        if response is None:
            response = self._grounded_answer(session, query, sources)

        self._update_failure_counter(session, response)
        self._finish(session, turn_id, query, response, sources, boundary.is_personal)
        return response

    def stream(self, session: Session, query: str):
        """Streaming variant of handle(): yields SSE-style event dicts (FR-1.4).

        Terminal outcomes (escalation, boundary, abstention) are short templated
        messages, emitted whole. Only the grounded-answer path streams tokens.
        Event shapes:
          {"type": "meta",  "kind": ..., "session_id": ...}
          {"type": "token", "text": ...}
          {"type": "done",  "kind": ..., "confidence": ..., "sources": [...], "escalation": ...}
        """
        query = query.strip()
        turn_id = uuid.uuid4().hex[:8]
        session.last_turn_id = turn_id
        session.record("user", query)

        boundary = detect_personal_request(query)
        sources = self._retrieve(session, query)

        decision = self._pre_llm_decision(session, query, boundary, sources)
        if decision is not None:
            yield {"type": "meta", "kind": decision.kind.value, "session_id": session.id}
            yield {"type": "token", "text": decision.text}
            self._update_failure_counter(session, decision)
            self._finish(session, turn_id, query, decision, sources, boundary.is_personal)
            yield self._done_event(decision)
            return

        # Grounded-answer path: stream tokens, guarding the leading output so the
        # ungrounded sentinel never reaches the user.
        yield {"type": "meta", "kind": ResponseKind.ANSWER.value, "session_id": session.id}
        top_score = sources[0].score if sources else 0.0
        answer = ""
        buf = ""
        decided = False
        abstained = False

        for chunk in self.generator.stream_answer(
            query, sources, history=self._model_history(session)
        ):
            if not chunk:
                continue
            if not decided:
                buf += chunk
                if len(buf) >= len(SENTINEL):
                    decided = True
                    if buf.strip() == SENTINEL:
                        abstained = True
                        break
                    yield {"type": "token", "text": buf}
                    answer += buf
                    buf = ""
            else:
                yield {"type": "token", "text": chunk}
                answer += chunk

        if not decided and not abstained:
            if buf.strip() == SENTINEL:
                abstained = True
            elif buf:
                yield {"type": "token", "text": buf}
                answer += buf

        if abstained or not answer.strip():
            resp = self._abstain(session, topic=session.last_topic)
            yield {"type": "token", "text": resp.text}
        else:
            cited = self._cite_for_stream(sources)
            session.last_topic = cited[0].category if cited else session.last_topic
            session.record("assistant", answer)
            resp = AssistantResponse(
                text=answer,
                kind=ResponseKind.ANSWER,
                sources=cited,
                confidence=self._confidence(top_score, grounded=True),
            )

        self._update_failure_counter(session, resp)
        self._finish(session, turn_id, query, resp, sources, boundary.is_personal)
        yield self._done_event(resp)

    def feedback(self, session: Session, helpful: bool, comment: str = "") -> None:
        """Capture per-answer feedback (FR-7.3)."""
        if session.last_turn_id is None:
            return
        self.analytics.log_feedback(
            session_id=session.id,
            turn_id=session.last_turn_id,
            helpful=helpful,
            comment=comment,
        )
        # "Not helpful" counts toward the failed-attempt escalation trigger.
        if not helpful:
            session.consecutive_failures += 1

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #
    def _retrieve(self, session: Session, query: str) -> list[RetrievedSource]:
        # Bias retrieval with the previous user turn so follow-ups resolve
        # ("...and what about Europe?") without losing the original topic.
        prior_user = [t["content"] for t in session.history[:-1] if t["role"] == "user"]
        search_query = query
        if prior_user:
            search_query = f"{prior_user[-1]} {query}"
        return self.retriever.retrieve(search_query, top_k=self.settings.top_k)

    def _pre_llm_decision(
        self,
        session: Session,
        query: str,
        boundary,
        sources: list[RetrievedSource],
    ) -> AssistantResponse | None:
        """Decide everything that doesn't require generating an answer.

        Returns a terminal response, or None to proceed to grounded generation.
        Shared by handle() and stream() so both branch identically.
        """
        # 1. Explicit human request always wins (FR-5.1).
        if wants_human(query):
            return self._escalate(
                session,
                reason="Customer asked to speak with a human.",
                topic=boundary.topic or session.last_topic,
            )
        # 2. Frustration / repeated failure -> proactive escalation (FR-5.2).
        if is_frustrated(query) or session.consecutive_failures >= self.settings.max_consecutive_failures:
            reason = (
                "Detected customer frustration."
                if is_frustrated(query)
                else f"{session.consecutive_failures} consecutive unresolved turns."
            )
            return self._escalate(session, reason=reason, topic=session.last_topic)
        # 3. Personalised-data boundary (FR-6).
        if boundary.is_personal:
            return self._handle_boundary(session, query, sources, boundary.topic)
        # 4. No sufficiently relevant passage -> abstain before calling the model
        #    (FR-2.6, FR-4.2). Removes any chance of an ungrounded guess.
        top_score = sources[0].score if sources else 0.0
        if top_score < self.settings.min_retrieval_score:
            return self._abstain(session, topic=session.last_topic)
        return None

    def _grounded_answer(
        self, session: Session, query: str, sources: list[RetrievedSource]
    ) -> AssistantResponse:
        top_score = sources[0].score if sources else 0.0
        result = self.generator.generate(
            query, sources, history=self._model_history(session)
        )

        if not result.grounded or not result.answer:
            return self._abstain(session, topic=session.last_topic)

        cited = self._resolve_sources(result.source_ids, sources)
        session.last_topic = cited[0].category if cited else session.last_topic
        confidence = self._confidence(top_score, grounded=True)
        session.record("assistant", result.answer)
        return AssistantResponse(
            text=result.answer,
            kind=ResponseKind.ANSWER,
            sources=cited,
            confidence=confidence,
        )

    def _handle_boundary(
        self,
        session: Session,
        query: str,
        sources: list[RetrievedSource],
        topic: str,
    ) -> AssistantResponse:
        session.last_topic = topic or session.last_topic
        general = ""
        cited: list[Document] = []

        # Offer the general, source-backed explanation where one exists (FR-6.4).
        if sources and sources[0].score >= self.settings.min_retrieval_score:
            result = self.generator.generate(
                query,
                sources,
                history=self._model_history(session),
                boundary_topic=topic,
            )
            if result.grounded and result.answer:
                general = result.answer
                cited = self._resolve_sources(result.source_ids, sources)

        if general:
            text = general
        else:
            text = (
                f"I can't see your personal account details here, so I can't tell you your "
                f"specific {topic or 'account information'}. "
            )
        text += (
            f"\n\nFor anything tied to your own account, I can connect you to "
            f"{self.settings.support_channel} (available {self.settings.support_hours})."
        )

        escalation = self._build_escalation(
            session,
            reason=f"Customer asked for personalised {topic or 'account'} data (out of v1 scope).",
            topic=topic or session.last_topic,
        )
        session.record("assistant", text)
        return AssistantResponse(
            text=text,
            kind=ResponseKind.BOUNDARY,
            sources=cited,
            confidence=self._confidence(sources[0].score if sources else 0.0, grounded=bool(general)),
            escalation=escalation,
        )

    def _abstain(self, session: Session, topic: str) -> AssistantResponse:
        text = (
            "I'm not sure about that one — I don't have a verified NovaCell answer I can "
            "stand behind, and I'd rather not guess. You could:\n"
            "  • Rephrase or add a bit more detail, or\n"
            "  • Ask about data, billing, SIM/eSIM, roaming, calls, or the app, or\n"
            f"  • Let me connect you to {self.settings.support_channel} "
            f"(available {self.settings.support_hours})."
        )
        session.record("assistant", text)
        return AssistantResponse(
            text=text,
            kind=ResponseKind.ABSTAIN,
            sources=[],
            confidence=0.0,
        )

    def _escalate(self, session: Session, reason: str, topic: str) -> AssistantResponse:
        escalation = self._build_escalation(session, reason=reason, topic=topic)
        text = (
            f"Let's get you to a person. I'm handing this to {self.settings.support_channel} "
            f"(available {self.settings.support_hours}) with everything we've covered so far, "
            "so you won't have to repeat yourself."
        )
        session.record("assistant", text)
        return AssistantResponse(
            text=text,
            kind=ResponseKind.ESCALATION,
            sources=[],
            confidence=0.0,
            escalation=escalation,
        )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _build_escalation(self, session: Session, reason: str, topic: str) -> Escalation:
        steps = [
            t["content"] if len(t["content"]) <= 140 else t["content"][:137] + "..."
            for t in session.transcript
            if t["role"] == "assistant"
        ]
        return Escalation(
            reason=reason,
            detected_topic=topic or "general",
            steps_tried=steps,
            transcript=list(session.transcript),
            channel=self.settings.support_channel,
            hours=self.settings.support_hours,
        )

    def _cite_for_stream(self, sources: list[RetrievedSource]) -> list[Document]:
        """Attribute a streamed answer by the passages it was grounded on.

        The streaming path produces plain prose (no model self-citation), so we
        cite the retrieved passages that cleared the relevance floor (FR-2.4).
        """
        floor = self.settings.min_retrieval_score
        docs = [rs.document for rs in sources if rs.score >= floor][:3]
        return docs or ([sources[0].document] if sources else [])

    def _done_event(self, response: AssistantResponse) -> dict:
        return {
            "type": "done",
            "kind": response.kind.value,
            "confidence": response.confidence,
            "sources": [{"id": d.id, "citation": d.citation} for d in response.sources],
            "escalation": response.escalation.summary() if response.escalation else None,
        }

    def _model_history(self, session: Session) -> list[dict]:
        # Exclude the current user turn (added by handle()); the generator
        # appends it with the sources block attached.
        return session.history[:-1]

    def _resolve_sources(
        self, source_ids: list[str], retrieved: list[RetrievedSource]
    ) -> list[Document]:
        """Map cited ids back to Documents, preferring the retrieved set."""
        retrieved_by_id = {rs.document.id: rs.document for rs in retrieved}
        docs: list[Document] = []
        seen: set[str] = set()
        for sid in source_ids:
            if sid in seen:
                continue
            doc = retrieved_by_id.get(sid) or self.retriever.by_id(sid)
            if doc:
                docs.append(doc)
                seen.add(sid)
        # If the model cited nothing resolvable, fall back to the top passage so
        # the answer is still attributable (FR-2.4).
        if not docs and retrieved:
            docs = [retrieved[0].document]
        return docs

    def _confidence(self, top_score: float, grounded: bool) -> float:
        if not grounded:
            return 0.0
        # Normalise the retrieval score against the "confident" threshold and
        # clamp to [0.5, 1.0] for grounded answers — grounding is the gate;
        # retrieval strength only modulates the displayed confidence.
        scaled = min(top_score / max(self.settings.confident_retrieval_score, 1e-6), 1.0)
        return round(0.5 + 0.5 * scaled, 2)

    def _update_failure_counter(self, session: Session, response: AssistantResponse) -> None:
        if response.kind == ResponseKind.ANSWER:
            session.consecutive_failures = 0
        elif response.kind == ResponseKind.ABSTAIN:
            session.consecutive_failures += 1
        elif response.kind == ResponseKind.ESCALATION:
            session.consecutive_failures = 0

    def _finish(
        self,
        session: Session,
        turn_id: str,
        query: str,
        response: AssistantResponse,
        sources: list[RetrievedSource],
        boundary: bool,
    ) -> None:
        self.analytics.log_interaction(
            session_id=session.id,
            turn_id=turn_id,
            question=query,
            kind=response.kind.value,
            confidence=response.confidence,
            retrieved=[(rs.document.id, rs.score) for rs in sources],
            cited_source_ids=[d.id for d in response.sources],
            escalated=response.escalated,
            boundary=boundary,
            answer=response.text,
        )
