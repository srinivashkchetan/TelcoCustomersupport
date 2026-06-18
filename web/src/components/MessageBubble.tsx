import type { Message } from "../types";
import { useConversation } from "../store/conversation";
import { SourceList } from "./SourceList";
import { FeedbackButtons } from "./FeedbackButtons";
import { EscalationCard } from "./EscalationCard";

/**
 * One message bubble. Assistant outcomes are styled distinctly so an abstention
 * or boundary decline never looks like a confident answer (UI-8, UI-9).
 */
export function MessageBubble({ message }: { message: Message }) {
  if (message.role === "user") {
    return (
      <li className="self-end max-w-[85%] rounded-2xl bg-nova px-3 py-2 text-nova-fg">
        {message.text}
      </li>
    );
  }

  const tone = toneFor(message);

  return (
    <li className={`self-start max-w-[90%] rounded-2xl border px-3 py-2 ${tone}`}>
      <p className="whitespace-pre-wrap">
        {message.text}
        {message.streaming && <span className="ml-0.5 animate-pulse">▍</span>}
      </p>

      {!message.streaming && message.kind === "answer" && (
        <SourceList sources={message.sources ?? []} confidence={message.confidence} />
      )}

      {!message.streaming && message.escalation && (
        <EscalationCard summary={message.escalation} />
      )}

      {!message.streaming && <AssistantFooter message={message} />}
    </li>
  );
}

function AssistantFooter({ message }: { message: Message }) {
  const rate = useConversation((s) => s.rate);
  // Feedback is offered on substantive answers (FR-7.3); pure escalation handoff
  // cards don't need a thumbs rating.
  if (message.kind === "escalation") return null;
  return (
    <FeedbackButtons
      value={message.feedback}
      onRate={(helpful) => void rate(message.id, helpful)}
    />
  );
}

function toneFor(m: Message): string {
  switch (m.kind) {
    case "abstain":
      return "border-amber-300 bg-amber-50 text-amber-900";
    case "boundary":
      return "border-sky-300 bg-sky-50 text-sky-900";
    case "escalation":
      return "border-violet-300 bg-violet-50 text-violet-900";
    default:
      return "border-gray-200 bg-gray-50 text-gray-900";
  }
}
