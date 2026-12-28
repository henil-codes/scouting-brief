import type { ContextTendency, Measure } from "../data/types";
import { formatAverage, formatCount, formatGap, SIDE } from "../lib/format";

interface Props {
  readonly tendencies: readonly ContextTendency[];
  readonly measures: readonly Measure[];
}

export function TimingContext({ tendencies, measures }: Props) {
  if (tendencies.length === 0) return null;
  return (
    <section aria-labelledby="timing" className="mt-10">
      <h2 id="timing" className="text-xl font-semibold">
        Timing, for context
      </h2>
      <p className="mt-1 text-sm text-muted">
        No verdicts here. In our tests, knowing a team's timing barely helped to predict its next match.
      </p>
      <div className="mt-3 overflow-x-auto rounded-lg border border-line bg-surface">
        <table className="w-full text-left text-sm tabular-nums">
          <thead className="text-muted">
            <tr className="border-b border-line *:px-4 *:py-2 *:font-normal">
              <th scope="col">Measure</th>
              <th scope="col">Team</th>
              <th scope="col">League</th>
              <th scope="col">Raw gap</th>
              <th scope="col">Rounds</th>
            </tr>
          </thead>
          <tbody>
            {tendencies.map((t) => (
              <tr key={`${t.side}-${t.measure}`} className="border-b border-line last:border-0 *:px-4 *:py-2">
                <th scope="row" className="font-normal">
                  {SIDE[t.side]}: {(measures.find((m) => m.id === t.measure)?.label ?? t.measure).toLowerCase()}
                </th>
                <td>{formatAverage(t.measure, t.team_average)}</td>
                <td>{t.league_average === null ? "Too few rounds" : formatAverage(t.measure, t.league_average)}</td>
                <td>{t.raw_gap === null ? "\u2013" : formatGap(t.measure, t.raw_gap)}</td>
                <td>{formatCount(t.team_rounds)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
