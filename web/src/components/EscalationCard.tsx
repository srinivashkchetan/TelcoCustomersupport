/**
 * Human-handoff card shown when the assistant escalates (UI-10, FR-5).
 * `summary` is the backend's escalation packet summary (route + hours + context).
 */
export function EscalationCard({ summary }: { summary: string }) {
  return (
    <div className="mt-2 rounded-lg border border-violet-200 bg-white/70 p-2 text-xs">
      <p className="mb-1 font-medium text-violet-900">Connecting you to a human</p>
      <pre className="whitespace-pre-wrap font-sans text-violet-900">{summary}</pre>
    </div>
  );
}
