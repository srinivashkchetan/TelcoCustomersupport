import { useQuery } from "@tanstack/react-query";
import { fetchStarters } from "../lib/api";
import { useConversation } from "../store/conversation";

/** Suggested Tier-1 starter prompts on an empty conversation (UI-5, FR-1.3). */
export function StarterChips() {
  const send = useConversation((s) => s.send);
  const busy = useConversation((s) => s.busy);
  const { data: starters = [], isError } = useQuery({
    queryKey: ["starters"],
    queryFn: ({ signal }) => fetchStarters(signal),
  });

  return (
    <div className="flex h-full flex-col justify-center gap-3 text-center">
      <p className="text-sm text-nova-muted">
        Hi! Ask me about data, billing, SIM, roaming, calls, or your account.
      </p>
      {isError ? (
        <p className="text-xs text-nova-muted">Type a question below to get started.</p>
      ) : (
        <ul className="flex flex-wrap justify-center gap-2">
          {starters.map((prompt) => (
            <li key={prompt}>
              <button
                disabled={busy}
                onClick={() => void send(prompt)}
                className="rounded-full border border-gray-300 px-3 py-1.5 text-left text-sm text-gray-700 hover:border-nova hover:text-nova disabled:opacity-50 focus:outline-none focus-visible:ring-2"
              >
                {prompt}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
