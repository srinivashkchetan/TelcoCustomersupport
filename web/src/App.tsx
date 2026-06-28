import * as Dialog from "@radix-ui/react-dialog";
import { ChatPanel } from "./components/ChatPanel";

/**
 * Top-level widget: a persistent, discoverable launcher (UI-1) that opens the
 * chat panel in an accessible Radix dialog (focus trap + ESC handling for free).
 */
export function App() {
  return (
    <Dialog.Root>
      <Dialog.Trigger asChild>
        <button
          className="fixed bottom-5 right-5 z-50 rounded-full bg-nova px-5 py-3 font-medium text-nova-fg shadow-lg focus:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
          aria-label="Ask NovaCell — open support chat"
        >
          Ask NovaCell
        </button>
      </Dialog.Trigger>

      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/30" />
        <Dialog.Content
          className="fixed bottom-5 right-5 z-50 flex h-[min(640px,90vh)] w-[min(420px,95vw)] flex-col overflow-hidden rounded-2xl bg-white shadow-2xl focus:outline-none"
          aria-label="NovaCell support assistant"
        >
          <ChatPanel />
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
