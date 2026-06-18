/** Always-visible-on-open AI-disclosure notice (UI-2, §5.3). */
export function DisclosureBanner() {
  return (
    <div className="bg-nova/5 px-4 py-2 text-xs text-nova-muted">
      You’re chatting with NovaCell’s AI assistant. It answers from NovaCell’s
      verified help content and can’t see your personal account.{" "}
      <a href="/privacy" className="underline focus:outline-none focus-visible:ring-2">
        Privacy notice
      </a>
      .
    </div>
  );
}
