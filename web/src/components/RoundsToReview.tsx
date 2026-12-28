import type { JudgedTendency } from "../data/types";
import { formatCount, formatDate, matchingLabel, plural, roundMoment, roundsNoun, roundValue } from "../lib/format";

export function RoundsToReview({ tendency: t }: { readonly tendency: JudgedTendency }) {
  if (t.rounds_to_review.length === 0 || t.matching_rounds === null) return null;
  return (
    <details className="mt-4 border-t border-line pt-3">
      <summary className="cursor-pointer text-sm font-semibold">
        {plural(t.rounds_to_review.length, "round")} to review
      </summary>
      <p className="mt-2 text-sm text-muted">
        {matchingLabel(t.measure, t.raw_gap)} in {formatCount(t.matching_rounds)} of{" "}
        {plural(t.team_rounds, roundsNoun(t.measure))}. These are examples picked because they fit the tendency, not a
        fair sample.
      </p>
      <ol className="mt-2 divide-y divide-line">
        {t.rounds_to_review.map((r, i) => (
          <li key={i} className="grid gap-x-4 py-2 text-sm sm:grid-cols-[9rem_1fr_14rem]">
            <span className="font-semibold">
              Round {r.round}{" "}
              <span className="font-normal text-muted">
                at {r.score}&ndash;{r.opponent_score}
              </span>
            </span>
            <span className="min-w-0 break-words">
              vs {r.opponent}
              <span className="block text-muted">
                {r.event}, {formatDate(r.date)}
              </span>
            </span>
            <span>
              {roundValue(t.measure, r)}
              <span className="block text-muted">{roundMoment(r)}</span>
            </span>
          </li>
        ))}
      </ol>
      <p className="mt-2 text-xs text-muted">
        Scores are before the round, this team first. Times count from the end of the buy phase. Round numbers leave out
        void rounds.
      </p>
    </details>
  );
}
