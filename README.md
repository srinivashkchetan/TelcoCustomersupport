# Nova Assist — NovaCell AI Self-Serve Support Assistant

A retrieval-grounded Tier-1 customer-support assistant, implementing the
[NovaCell PRD](./NovaCell_AI_Support_Assistant_PRD.md). It answers plain-language
customer questions using **only** NovaCell's verified sources (FAQ, resolved
tickets, PDF user guide), abstains when it isn't sure, recognises out-of-scope
personalised-account requests, and escalates gracefully to a human — never
inventing prices, policies, or facts.

## What it does

| PRD requirement | Where it lives |
|---|---|
| Conversational, multi-turn chat (FR-1) | `assistant.Session`, `cli.py`, `api.py` |
| Web/app surface + streamed answers (FR-1.1, FR-1.4) | `api.py` (`/chat`, SSE `/chat/stream`) |
| Retrieval-grounded answers over 3 sources (FR-2.1, FR-3.1) | `ingest.py`, `retriever.py` |
| Grounded generation; never states ungrounded facts (FR-2.2/2.3) | `generation.py` (system prompt + structured output) |
| Source attribution (FR-2.4) | every answer carries `sources` |
| Confidence-based abstention (FR-4) | retrieval-score gate + model `grounded` flag in `assistant.py` |
| Graceful human escalation with context (FR-5) | `Escalation` packet in `assistant.py` |
| Boundary handling — no personalised data in v1 (FR-6) | `boundary.py` |
| PII redaction, prompt-injection guard (FR-7.1–7.3) | `boundary.redact_pii`, system prompt |
| Feedback capture + analytics logging (FR-7.3/7.4) | `analytics.py` |
| Content management without an engineering release (FR-3.2) | `ops.py` |
| Operational tuning without a code release (FR-4.4) | `config.py` (env vars) |

## Architecture (one turn)

```
customer message
      │
      ▼
 wants human? ───────────────► ESCALATE (with transcript + topic + steps tried)
      │ no
      ▼
 frustrated / repeated fails? ─► ESCALATE
      │ no
      ▼
 personalised-data request? ──► BOUNDARY: decline specifics, give general
      │ no                       source-backed answer, offer human
      ▼
 retrieve top-k from FAQ + tickets + guide   (TF-IDF cosine)
      │
      ├─ nothing relevant ─────► ABSTAIN: say so, offer rephrase / topics / human
      │
      ▼
 grounded generation (Claude claude-opus-4-8, sources-only, JSON-structured)
      │
      ├─ model says not grounded ─► ABSTAIN
      │
      ▼
 ANSWER with source attribution + confidence + feedback prompt
```

Everything is logged (PII-redacted) to `logs/interactions.jsonl`; feedback to
`logs/feedback.jsonl`.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env          # add your ANTHROPIC_API_KEY for grounded generation
```

**No API key?** It still runs. Nova Assist falls back to an offline *extractive*
mode: it retrieves the best-matching verified passage and returns it verbatim
with attribution, or abstains. The fallback never fabricates, so grounding holds
even offline — handy for development and for the graceful-degradation path (§5.2).

## Run

```bash
# Interactive chat
python -m novacell_assistant.cli

# One-shot
python -m novacell_assistant.cli --ask "My eSIM won't activate after install"

# HTTP API (for web/app front-ends)
uvicorn novacell_assistant.api:app --reload    # http://127.0.0.1:8000

# Content ops (FR-3.2) — edit sources, then restart to re-index
python -m novacell_assistant.ops list
python -m novacell_assistant.ops add --question "..." --answer "..." --category data
python -m novacell_assistant.ops retire --id 7

# Tests (no API key needed)
python tests/test_nova.py
```

In the chat, `/yes` `/no` give feedback, `/human` escalates, `/sources` shows the
last answer's sources, `/clear` starts over, `/quit` exits.

### HTTP API

The same `Assistant` is exposed over HTTP for web/app front-ends (FR-1.1):

| Method | Path | Purpose |
|---|---|---|
| `GET`  | `/healthz` | Liveness + active backend |
| `GET`  | `/starters` | The six Tier-1 starter prompts (FR-1.3) |
| `POST` | `/chat` | Grounded answer (JSON) |
| `POST` | `/chat/stream` | Grounded answer streamed as **SSE** (FR-1.4) |
| `POST` | `/feedback` | Per-answer helpful/not-helpful (FR-7.3) |
| `POST` | `/sessions/{id}/clear` | Reset a conversation (FR-1.5) |

```bash
# Non-streaming
curl -s localhost:8000/chat -H 'content-type: application/json' \
  -d '{"message":"How do I turn on roaming before I travel?"}'

# Streaming (Server-Sent Events) — meta, then token*, then done
curl -N localhost:8000/chat/stream -H 'content-type: application/json' \
  -d '{"message":"My eSIM won'\''t activate"}'
```

SSE event stream:
```
data: {"type":"meta","kind":"answer","session_id":"..."}
data: {"type":"token","text":"Log in to MyTelecom > ..."}
data: {"type":"done","kind":"answer","confidence":1.0,"sources":[{"id":"FAQ-9",...}],"escalation":null}
```

Only the grounded-answer path streams tokens; terminal outcomes (abstain,
boundary, escalation) are short templated messages emitted whole. The streaming
backend produces plain prose and emits a sentinel when it can't ground an answer
— the sentinel is caught server-side and converted to an abstention, so it never
reaches the user.

## Design notes

- **Grounding is enforced two ways.** Retrieval must clear a relevance floor
  *and* the model must self-report `grounded: true` with cited source ids;
  otherwise the assistant abstains. False confidence is treated as worse than
  over-abstention (§5.1), so the gates are conservative.
- **Boundary precision matters.** "How do I change my plan?" and "what is a
  pro-rata charge on my bill?" are answered; "what's my balance?" and "why is my
  bill higher this month?" are declined and routed. See `tests/test_nova.py`.
- **Retrieval is TF-IDF, by design.** The corpus is small and a lexical index is
  deterministic, debuggable, and needs no model download or network call. The
  `Retriever.retrieve` interface is unchanged if you later swap in dense
  embeddings.
- **Prompt caching** is applied to the (stable) grounding system prompt; the
  variable retrieved sources ride after the cached prefix.

## Layout

```
novacell_assistant/
  config.py        # tunable settings (model, thresholds) from env (FR-4.4)
  models.py        # Document, RetrievedSource, AssistantResponse, Escalation
  ingest.py        # load FAQ csv + tickets db + PDF guide -> Documents (FR-3.1)
  retriever.py     # TF-IDF retrieval index (FR-2.1)
  boundary.py      # personalised-data detection + PII redaction (FR-6, FR-7)
  generation.py    # Claude grounded generation + offline fallback (FR-2)
  assistant.py     # per-turn orchestration, sessions, escalation (FR-1/4/5)
  analytics.py     # interaction + feedback logging (FR-7.3/7.4)
  ops.py           # Support Ops content management (FR-3.2)
  cli.py           # interactive chat surface (FR-1)
  api.py           # FastAPI HTTP surface incl. SSE streaming (FR-1.1/1.4)
tests/test_nova.py # decision-path + streaming tests (offline)
tests/test_api.py  # HTTP API tests (offline; skips if FastAPI absent)
data/              # faq.csv, tickets.db, telecom_guide.pdf
```
