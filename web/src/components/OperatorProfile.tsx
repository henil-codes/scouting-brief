import type { MapTotals, Side, SideTotals } from "../data/types";
import { formatAverage, formatCount, plural, SIDE } from "../lib/format";
import { type Frame, notDrawn, place } from "../lib/grid";
import type { VerdictTendency } from "../lib/rank";
import { CellMap, SquareTable } from "./CellMap";

const FULL_COLOUR = 5; // kills in one square, unless a square has more

interface Props {
  readonly team: MapTotals;
  readonly frame: Frame;
  readonly tendencies: readonly VerdictTendency[];
}

export function OperatorProfile({ team, frame, tendencies }: Props) {
  const counts = [team.attack, team.defence].flatMap((s) => s.operator_kills.cells.map((c) => c.count));
  const strongest = Math.max(FULL_COLOUR, ...counts);
  return (
    <section aria-labelledby="operator-profile" className="mt-10">
      <h2 id="operator-profile" className="text-xl font-semibold">
        Operator profile
      </h2>
      <p className="mt-1 text-sm text-muted">
        How often the team holds an Operator on a full buy, and where the killer stood for its Operator kills. The kill
        squares are plain counts with no verdict: a handful of kills can come from one match.
      </p>
      <div className="mt-3 grid gap-4 md:grid-cols-2">
        {(["attack", "defence"] as const).map((side) => (
          <SidePanel
            key={side}
            side={side}
            totals={team[side]}
            frame={frame}
            strongest={strongest}
            tendency={tendencies.find((t) => t.measure === "operator" && t.side === side)}
          />
        ))}
      </div>
    </section>
  );
}

interface SideProps {
  readonly side: Side;
  readonly totals: SideTotals;
  readonly frame: Frame;
  readonly strongest: number;
  readonly tendency: VerdictTendency | undefined;
}

function SidePanel({ side, totals, frame, strongest, tendency }: SideProps) {
  const kills = totals.operator_kills;
  const squares = place(kills, frame);
  const missing = notDrawn(kills, frame);
  const name = `${SIDE[side]}: where the team's Operator kills came from`;
  return (
    <div role="group" aria-label={`${SIDE[side]}: Operator profile`} className="min-w-0 rounded-lg border border-line bg-surface p-4">
      <h3 className="text-lg font-semibold">{SIDE[side]}</h3>
      <HoldRate totals={totals} tendency={tendency} />
      <p className="mt-3 text-sm">
        <strong>{plural(kills.total, "Operator kill")}</strong> in {plural(totals.rounds, "round")} of any buy.
        {missing > 0 && ` ${formatCount(missing)} not on the grid.`}
      </p>
      {squares.length > 0 && (
        <div className="mt-2">
          <CellMap
            name={name}
            frame={frame}
            squares={squares.map((s) => ({
              ...s,
              label: String(s.count),
              tint: s.count / strongest,
              detail: `${plural(s.count, "Operator kill")} from here`,
            }))}
          />
          <SquareTable
            caption={name}
            columns={["Kills"]}
            rows={squares.map((s) => ({ ...s, values: [formatCount(s.count)] }))}
          />
        </div>
      )}
    </div>
  );
}

function HoldRate({ totals, tendency: t }: Pick<SideProps, "totals" | "tendency">) {
  if (!t) return <p className="mt-1 text-sm">No full-buy rounds, so no hold rate.</p>;
  return (
    <p className="mt-1 text-sm">
      Held one in <strong>{formatCount(totals.operator_rounds)}</strong> of{" "}
      <strong>{plural(totals.full_buy_rounds, "full-buy round")}</strong> (
      {formatAverage("operator", t.team_average)}).{" "}
      {t.league_average === null
        ? "The league has too few rounds here to compare with."
        : `League: ${formatAverage("operator", t.league_average)} over ${formatCount(t.league_rounds)}.`}{" "}
      Verdict on its card: <strong>{t.verdict}</strong>.
    </p>
  );
}
