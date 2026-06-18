"""HTTP surface for Nova Assist — the API a web/app front-end calls (FR-1.1).

Endpoints
    GET  /healthz            liveness + active backend
    GET  /starters           the six Tier-1 starter prompts (FR-1.3)
    POST /chat               grounded answer (non-streaming JSON)
    POST /chat/stream        grounded answer streamed as SSE (FR-1.4)
    POST /feedback           per-answer helpful/not-helpful (FR-7.3)
    POST /sessions/{id}/clear  reset a conversation (FR-1.5)

Sessions are held in memory keyed by session_id. This is fine for a single
process / demo; a production deployment would back them with a shared store so
they survive restarts and span replicas.

Run:  uvicorn novacell_assistant.api:app --reload
"""

from __future__ import annotations

import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .assistant import STARTER_PROMPTS, Assistant, Session
from .config import load_settings
from .models import AssistantResponse

_settings = load_settings()

app = FastAPI(title="Nova Assist", version="1.0.0")

# Allow the browser front-end (PRD §9) to call the API. Origins are configurable
# via NOVA_CORS_ORIGINS; the Vite dev-server defaults are allowed for local use.
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_assistant = Assistant(_settings)
_sessions: dict[str, Session] = {}


def _get_session(session_id: str | None) -> Session:
    if session_id and session_id in _sessions:
        return _sessions[session_id]
    session = Session(session_id)
    _sessions[session.id] = session
    return session


def _serialize(response: AssistantResponse, session_id: str) -> dict:
    return {
        "session_id": session_id,
        "kind": response.kind.value,
        "answer": response.text,
        "confidence": response.confidence,
        "escalated": response.escalated,
        "sources": [
            {"id": d.id, "citation": d.citation, "category": d.category}
            for d in response.sources
        ],
        "escalation": response.escalation.summary() if response.escalation else None,
    }


# --------------------------------------------------------------------------- #
# Schemas
# --------------------------------------------------------------------------- #
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    session_id: str | None = None


class FeedbackRequest(BaseModel):
    session_id: str
    helpful: bool
    comment: str = ""


# --------------------------------------------------------------------------- #
# Endpoints
# --------------------------------------------------------------------------- #
@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "backend": _assistant.backend_label}


@app.get("/starters")
def starters() -> dict:
    return {"starters": STARTER_PROMPTS}


@app.post("/chat")
def chat(req: ChatRequest) -> dict:
    session = _get_session(req.session_id)
    response = _assistant.handle(session, req.message)
    return _serialize(response, session.id)


@app.post("/chat/stream")
def chat_stream(req: ChatRequest) -> StreamingResponse:
    session = _get_session(req.session_id)

    def event_source():
        for event in _assistant.stream(session, req.message):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    # Headers help proxies pass the stream through without buffering.
    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(
        event_source(), media_type="text/event-stream", headers=headers
    )


@app.post("/feedback")
def feedback(req: FeedbackRequest) -> dict:
    session = _sessions.get(req.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="unknown session_id")
    _assistant.feedback(session, helpful=req.helpful, comment=req.comment)
    return {"status": "recorded"}


@app.post("/sessions/{session_id}/clear")
def clear_session(session_id: str) -> dict:
    session = _sessions.get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="unknown session_id")
    session.reset()
    return {"status": "cleared", "session_id": session_id}
