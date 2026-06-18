/** Per-answer helpful / not-helpful rating (UI-11, FR-7.3). */
export function FeedbackButtons({
  value,
  onRate,
}: {
  value?: "up" | "down";
  onRate: (helpful: boolean) => void;
}) {
  if (value) {
    return (
      <p className="mt-2 text-xs text-nova-muted">
        Thanks for the feedback{value === "up" ? " 👍" : " 👎"}.
      </p>
    );
  }
  return (
    <div className="mt-2 flex items-center gap-2 text-xs text-nova-muted">
      <span>Was this helpful?</span>
      <button
        onClick={() => onRate(true)}
        aria-label="Mark answer helpful"
        className="rounded px-1 hover:bg-black/5 focus:outline-none focus-visible:ring-2"
      >
        👍
      </button>
      <button
        onClick={() => onRate(false)}
        aria-label="Mark answer not helpful"
        className="rounded px-1 hover:bg-black/5 focus:outline-none focus-visible:ring-2"
      >
        👎
      </button>
    </div>
  );
}
