import * as Dialog from "@radix-ui/react-dialog";
import { useConversation } from "../store/conversation";
import { DisclosureBanner } from "./DisclosureBanner";
import { Transcript } from "./Transcript";
import { Composer } from "./Composer";

/** The chat panel chrome: header (UI-12 clear), disclosure (UI-2), transcript, composer. */
export function ChatPanel() {
  const clear = useConversation((s) => s.clear);
  const hasMessages = useConversation((s) => s.messages.length > 0);
  const error = useConversation((s) => s.error);

  return (
    <div className="flex h-full flex-col">
      <header className="flex items-center justify-between border-b border-gray-200 px-4 py-3">
        <Dialog.Title className="text-base font-semibold text-gray-900">
          NovaCell Assistant
        </Dialog.Title>
        <div className="flex items-center gap-2">
          <button
            onClick={() => void clear()}
            disabled={!hasMessages}
            className="rounded px-2 py-1 text-sm text-nova-muted hover:text-gray-900 disabled:opacity-40 focus:outline-none focus-visible:ring-2"
          >
            New chat
          </button>
          <Dialog.Close asChild>
            <button
              aria-label="Close chat"
              className="rounded px-2 py-1 text-nova-muted hover:text-gray-900 focus:outline-none focus-visible:ring-2"
            >
              ✕
            </button>
          </Dialog.Close>
        </div>
      </header>

      <DisclosureBanner />

      <Transcript />

      {error && (
        <p role="alert" className="px-4 py-1 text-sm text-red-600">
          {error}
        </p>
      )}

      <Composer />
    </div>
  );
}
