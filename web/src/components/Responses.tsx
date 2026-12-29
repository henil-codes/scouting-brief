import type { VerdictTendency } from "../lib/rank";
import { RESPONSES_NOTE, responsesFor, WATCH_NOTE } from "../lib/responses";

export function Responses({ tendency: t }: { readonly tendency: VerdictTendency }) {
  const options = responsesFor(t);
  if (options.length === 0) return null;
  return (
    <details className="mt-4 border-t border-line pt-3">
      <summary className="cursor-pointer text-sm font-semibold">{options.length} ways to respond</summary>
      <p className="mt-2 text-sm text-muted">
        {RESPONSES_NOTE} {t.verdict === "Watch" && WATCH_NOTE}
      </p>
      <ul className="mt-2 space-y-3 text-sm">
        {options.map((o) => (
          <li key={o.name}>
            <p>
              <strong>{o.name}.</strong> {o.action}
            </p>
            <p className="text-muted">Assumes: {o.assumes}</p>
            <p className="text-muted">Risk: {o.risk}</p>
          </li>
        ))}
      </ul>
    </details>
  );
}
