import type { ChatResponse, StreamEvent } from "../types";

// All requests go through the Vite dev proxy (/api -> FastAPI) so the browser
// stays same-origin; override with VITE_API_BASE for other deployments.
const BASE = import.meta.env.VITE_API_BASE ?? "/api";

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    throw new ApiError(res.status, await safeText(res));
  }
  return (await res.json()) as T;
}

async function safeText(res: Response): Promise<string> {
  try {
    return await res.text();
  } catch {
    return res.statusText;
  }
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** The six Tier-1 starter prompts (FR-1.3). */
export async function fetchStarters(signal?: AbortSignal): Promise<string[]> {
  const res = await fetch(`${BASE}/starters`, { signal });
  const data = await json<{ starters: string[] }>(res);
  return data.starters;
}

/** Non-streaming grounded answer (FR-1.1) — also the streaming fallback. */
export async function postChat(
  message: string,
  sessionId: string | null,
  signal?: AbortSignal,
): Promise<ChatResponse> {
  const res = await fetch(`${BASE}/chat`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
    signal,
  });
  return json<ChatResponse>(res);
}

/** Record per-answer feedback (FR-7.3). */
export async function postFeedback(
  sessionId: string,
  helpful: boolean,
  comment = "",
): Promise<void> {
  const res = await fetch(`${BASE}/feedback`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, helpful, comment }),
  });
  await json<unknown>(res);
}

/** Reset a conversation (FR-1.5). */
export async function clearSession(sessionId: string): Promise<void> {
  const res = await fetch(`${BASE}/sessions/${encodeURIComponent(sessionId)}/clear`, {
    method: "POST",
  });
  await json<unknown>(res);
}

/**
 * Stream a grounded answer from POST /chat/stream.
 *
 * The stream endpoint is a POST (it carries the message + session), so the
 * native EventSource API (GET-only) can't be used. We read the SSE body off the
 * fetch ReadableStream and parse `data: {...}` frames ourselves (PRD §9.3).
 * Yields meta -> token* -> done in order.
 */
export async function* streamChat(
  message: string,
  sessionId: string | null,
  signal?: AbortSignal,
): AsyncGenerator<StreamEvent> {
  const res = await fetch(`${BASE}/chat/stream`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
    signal,
  });
  if (!res.ok || !res.body) {
    throw new ApiError(res.status, await safeText(res));
  }

  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;

      // SSE frames are separated by a blank line.
      let sep: number;
      while ((sep = buffer.indexOf("\n\n")) !== -1) {
        const frame = buffer.slice(0, sep);
        buffer = buffer.slice(sep + 2);
        const event = parseFrame(frame);
        if (event) yield event;
      }
    }
    const tail = parseFrame(buffer);
    if (tail) yield tail;
  } finally {
    reader.releaseLock();
  }
}

function parseFrame(frame: string): StreamEvent | null {
  // A frame may contain multiple `data:` lines; concatenate per the SSE spec.
  const data = frame
    .split("\n")
    .filter((line) => line.startsWith("data:"))
    .map((line) => line.slice(5).trimStart())
    .join("\n");
  if (!data) return null;
  try {
    return JSON.parse(data) as StreamEvent;
  } catch {
    return null;
  }
}
