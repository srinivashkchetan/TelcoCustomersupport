import { create } from "zustand";
import type { Message, Source } from "../types";
import {
  ApiError,
  clearSession as apiClear,
  postChat,
  postFeedback,
  streamChat,
} from "../lib/api";

let counter = 0;
const nextId = () => `m${Date.now()}-${counter++}`;

interface ConversationState {
  sessionId: string | null;
  messages: Message[];
  /** True while a turn is in flight — blocks send (PRD §9.2). */
  busy: boolean;
  error: string | null;

  send: (text: string) => Promise<void>;
  rate: (messageId: string, helpful: boolean, comment?: string) => Promise<void>;
  clear: () => Promise<void>;
}

export const useConversation = create<ConversationState>((set, get) => ({
  sessionId: null,
  messages: [],
  busy: false,
  error: null,

  async send(text) {
    const trimmed = text.trim();
    if (!trimmed || get().busy) return;

    const userMsg: Message = { id: nextId(), role: "user", text: trimmed };
    const botId = nextId();
    const botMsg: Message = { id: botId, role: "assistant", text: "", streaming: true };
    set((s) => ({
      messages: [...s.messages, userMsg, botMsg],
      busy: true,
      error: null,
    }));

    const patch = (fields: Partial<Message>) =>
      set((s) => ({
        messages: s.messages.map((m) => (m.id === botId ? { ...m, ...fields } : m)),
      }));

    try {
      for await (const ev of streamChat(trimmed, get().sessionId)) {
        if (ev.type === "meta") {
          set({ sessionId: ev.session_id });
          patch({ kind: ev.kind });
        } else if (ev.type === "token") {
          patch({ text: (get().messages.find((m) => m.id === botId)?.text ?? "") + ev.text });
        } else if (ev.type === "done") {
          patch({
            kind: ev.kind,
            confidence: ev.confidence,
            sources: ev.sources as Source[],
            escalation: ev.escalation,
            streaming: false,
          });
        }
      }
      // If the stream produced no terminal frame, fall back to non-streaming.
      const finalMsg = get().messages.find((m) => m.id === botId);
      if (finalMsg?.streaming) {
        const resp = await postChat(trimmed, get().sessionId);
        set({ sessionId: resp.session_id });
        patch({
          text: resp.answer,
          kind: resp.kind,
          confidence: resp.confidence,
          sources: resp.sources,
          escalation: resp.escalation,
          streaming: false,
        });
      }
    } catch (err) {
      // Graceful degradation: never leave a broken/empty bubble (§5.2).
      const message =
        err instanceof ApiError
          ? `The assistant is unavailable right now (${err.status}).`
          : "Something went wrong reaching the assistant.";
      patch({
        text: "I'm having trouble answering right now. You can try again, or talk to a human.",
        kind: "escalation",
        streaming: false,
      });
      set({ error: message });
    } finally {
      set({ busy: false });
    }
  },

  async rate(messageId, helpful, comment = "") {
    const { sessionId } = get();
    if (!sessionId) return;
    // Optimistic — feedback is non-blocking and best-effort.
    set((s) => ({
      messages: s.messages.map((m) =>
        m.id === messageId ? { ...m, feedback: helpful ? "up" : "down" } : m,
      ),
    }));
    try {
      await postFeedback(sessionId, helpful, comment);
    } catch {
      /* swallow — a failed feedback post must not disrupt the chat */
    }
  },

  async clear() {
    const { sessionId } = get();
    if (sessionId) {
      try {
        await apiClear(sessionId);
      } catch {
        /* ignore — we reset the client regardless */
      }
    }
    set({ messages: [], error: null, busy: false });
  },
}));
