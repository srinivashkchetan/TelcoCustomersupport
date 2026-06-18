import type { Source } from "../types";

/** Expandable source attribution for a grounded answer (UI-7, FR-2.4). */
export function SourceList({
  sources,
  confidence,
}: {
  sources: Source[];
  confidence?: number;
}) {
  if (sources.length === 0) return null;
  return (
    <details className="mt-2 text-xs text-nova-muted">
      <summary className="cursor-pointer select-none focus:outline-none focus-visible:ring-2">
        Sources ({sources.length})
        {typeof confidence === "number" && (
          <span className="ml-1">· confidence {Math.round(confidence * 100)}%</span>
        )}
      </summary>
      <ul className="mt-1 flex flex-col gap-1">
        {sources.map((s) => (
          <li key={s.id} className="rounded bg-white/60 px-2 py-1">
            <span className="font-medium">{s.id}</span> — {s.citation}
          </li>
        ))}
      </ul>
    </details>
  );
}
