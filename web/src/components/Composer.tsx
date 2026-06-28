import { useState, type KeyboardEvent } from "react";
import { useConversation } from "../store/conversation";

const MAX_CHARS = 1000;

/**
 * Message composer (UI-6). Enter sends, Shift+Enter inserts a newline, and send
 * is blocked while a turn is streaming so turns can't interleave (PRD §9.2).
 */
export function Composer() {
  const [text, setText] = useState("");
  const send = useConversation((s) => s.send);
  const busy = useConversation((s) => s.busy);

  const submit = () => {
    const value = text.trim();
    if (!value || busy) return;
    void send(value);
    setText("");
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="border-t border-gray-200 p-3">
      <div className="flex items-end gap-2">
        <label htmlFor="nova-composer" className="sr-only">
          Type your question
        </label>
        <textarea
          id="nova-composer"
          value={text}
          onChange={(e) => setText(e.target.value.slice(0, MAX_CHARS))}
          onKeyDown={onKeyDown}
          rows={1}
          placeholder="Type your question…"
          className="max-h-32 flex-1 resize-none rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-nova focus:outline-none focus-visible:ring-2"
        />
        <button
          onClick={submit}
          disabled={busy || text.trim().length === 0}
          className="rounded-lg bg-nova px-4 py-2 text-sm font-medium text-nova-fg disabled:opacity-50 focus:outline-none focus-visible:ring-2"
        >
          {busy ? "…" : "Send"}
        </button>
      </div>
    </div>
  );
}
