// Types mirror the FastAPI contract in novacell_assistant/api.py and
// assistant.py. Keep these in sync with the backend serializers.

/** The four terminal outcomes the assistant can produce. */
export type ResponseKind = "answer" | "abstain" | "boundary" | "escalation";

/** A NovaCell source an answer was grounded in (FR-2.4). */
export interface Source {
  id: string;
  citation: string;
  /** Present on /chat responses; omitted from streamed `done` events. */
  category?: string;
}

/** Non-streaming POST /chat response. */
export interface ChatResponse {
  session_id: string;
  kind: ResponseKind;
  answer: string;
  confidence: number;
  escalated: boolean;
  sources: Source[];
  /** Human-handoff context summary, or null (FR-5.3). */
  escalation: string | null;
}

// --- SSE frames from POST /chat/stream (meta -> token* -> done) ---

export interface MetaEvent {
  type: "meta";
  kind: ResponseKind;
  session_id: string;
}

export interface TokenEvent {
  type: "token";
  text: string;
}

export interface DoneEvent {
  type: "done";
  kind: ResponseKind;
  confidence: number;
  sources: Source[];
  escalation: string | null;
}

export type StreamEvent = MetaEvent | TokenEvent | DoneEvent;

/** A rendered message in the transcript. */
export interface Message {
  id: string;
  role: "user" | "assistant";
  text: string;
  /** Assistant-only metadata, filled once the turn completes. */
  kind?: ResponseKind;
  confidence?: number;
  sources?: Source[];
  escalation?: string | null;
  /** True while tokens are still streaming into this message. */
  streaming?: boolean;
  /** Local feedback state once the user rates the answer (FR-7.3). */
  feedback?: "up" | "down";
}
