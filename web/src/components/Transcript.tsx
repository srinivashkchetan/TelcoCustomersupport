import { useEffect, useRef } from "react";
import { useConversation } from "../store/conversation";
import { MessageBubble } from "./MessageBubble";
import { StarterChips } from "./StarterChips";

/** Scrollable conversation transcript (UI-3) with starters on an empty thread (UI-5). */
export function Transcript() {
  const messages = useConversation((s) => s.messages);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  return (
    <div className="flex-1 overflow-y-auto px-4 py-3">
      {messages.length === 0 ? (
        <StarterChips />
      ) : (
        <ul className="flex flex-col gap-3">
          {messages.map((m) => (
            <MessageBubble key={m.id} message={m} />
          ))}
        </ul>
      )}
      {/* Streamed assistant tokens are announced politely to screen readers (UI-14). */}
      <div aria-live="polite" className="sr-only">
        {messages.at(-1)?.role === "assistant" ? messages.at(-1)?.text : ""}
      </div>
      <div ref={endRef} />
    </div>
  );
}
