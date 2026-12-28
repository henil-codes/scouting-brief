import { useState } from "react";
import type { LeagueMap, MapTotals, Side, SideTotals } from "../data/types";
import { formatCount, formatShare, formatShareGap, plural, SIDE } from "../lib/format";
import { compare, type Compared, type Frame, notDrawn } from "../lib/grid";
import type { VerdictTendency } from "../lib/rank";
import { CellMap, type MapSquare, SquareTable } from "./CellMap";

// Fixed, so a colour means the same for every opponent and map.
const FULL_GAP = 0.1;
const FULL_SHARE = 0.3;

type View = "gap" | "team";

interface Props {
  readonly team: MapTotals;
  readonly league: LeagueMap;
  readonly frame: Frame;
  readonly cellSize: number;
  readonly tendencies: readonly VerdictTendency[];
}

export function UtilityMap({ team, league, frame, cellSize, tendencies }: Props) {
  const [view, setView] = useState<View>("gap");
  return (
    <section aria-labelledby="utility-map" className="mt-10">
      <h2 id="utility-map" className="text-xl font-semibold">
        Early utility map
      </h2>
      <p className="mt-1 text-sm text-muted">
        Where the team stood when it used abilities in the first 20 seconds, not where they landed. This describes past
        rounds and has no verdict: small samples show large differences by chance, so check the counts.
      </p>
      <fieldset className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-sm">
        <legend className="sr-only">Show on the map</legend>
        {(
          [
            ["gap", "Difference from the league"],
            ["team", "This team only"],
          ] as const
        ).map(([id, label]) => (
          <label key={id} className="flex cursor-pointer items-center gap-1.5 py-1">
            <input type="radio" name="utility-view" className="accent-accent" checked={view === id} onChange={() => setView(id)} />
            {label}
          </label>
        ))}
      </fieldset>
      <Legend view={view} />
      <div className="mt-3 grid gap-4 md:grid-cols-2">
        {(["attack", "defence"] as const).map((side) => (
          <SidePanel
            key={side}
            side={side}
            view={view}
            team={team[side]}
            league={league[side]}
            frame={frame}
            tendency={tendencies.find((t) => t.measure === "early_abilities" && t.side === side)}
          />
        ))}
      </div>
      <p className="mt-2 text-xs text-muted">
        The maps on this page are plain grids seen from above, with squares {cellSize} m wide. Grey squares are places
        the league has used. The grid is not lined up with the in-game minimap and may be turned compared with it.
      </p>
    </section>
  );
}

function Legend({ view }: { readonly view: View }) {
  const swatch = (colour: string) => <span aria-hidden="true" className={`inline-block size-3 rounded-sm ${colour}`} />;
  return (
    <p className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
      {view === "gap" ? (
        <>
          <span className="flex items-center gap-1.5">{swatch("bg-more/60")} + larger share than the league</span>
          <span className="flex items-center gap-1.5">{swatch("bg-less/60")} &minus; smaller share</span>
          <span>In percentage points. Full colour from {FULL_GAP * 100}. No number: under 1.</span>
        </>
      ) : (
        <span className="flex items-center gap-1.5">
          {swatch("bg-more/60")} Share of the team's early abilities. Full colour from {FULL_SHARE * 100}%.
        </span>
      )}
    </p>
  );
}

interface SideProps {
  readonly side: Side;
  readonly view: View;
  readonly team: SideTotals;
  readonly league: SideTotals;
  readonly frame: Frame;
  readonly tendency: VerdictTendency | undefined;
}

function SidePanel({ side, view, team, league, frame, tendency }: SideProps) {
  const casts = team.early_abilities;
  const missing = notDrawn(casts, frame);
  // The same minimum as the verdicts, so the map never says more than the card.
  const comparable = tendency !== undefined && tendency.verdict !== "Not enough data";
  const hidden = view === "gap" && !comparable;
  const rows = compare(casts, league.early_abilities, frame);
  const name = `${SIDE[side]}: where early abilities were used from, ${view === "gap" ? "compared with the league" : "this team"}`;
  return (
    <div role="group" aria-label={`${SIDE[side]}: early utility`} className="min-w-0 rounded-lg border border-line bg-surface p-4">
      <h3 className="text-lg font-semibold">{SIDE[side]}</h3>
      <p className="mt-1 text-sm">
        <strong>{plural(casts.total, "early ability", "early abilities")}</strong> in{" "}
        <strong>{plural(team.rounds, "round")}</strong>.{missing > 0 && ` ${formatCount(missing)} not on the grid.`}
        {comparable && ` League: ${formatCount(league.early_abilities.total)} in ${formatCount(league.rounds)}.`}
      </p>
      {hidden ? (
        <p className="mt-3 text-sm">
          <strong>Not enough data</strong> to compare with the league. Choose "This team only" to see the squares so far.
        </p>
      ) : casts.located > 0 ? (
        <div className="mt-2">
          <CellMap name={name} frame={frame} squares={view === "gap" ? rows.map(asGap) : rows.filter((r) => r.count > 0).map(asShare)} />
          {view === "gap" ? (
            <SquareTable
              caption={name}
              columns={["Used", "Team", "League", "Gap"]}
              rows={rows.map((r) => ({
                ...r,
                values: [formatCount(r.count), formatShare(r.share), formatShare(r.leagueShare), formatShareGap(r.gap)],
              }))}
            />
          ) : (
            <SquareTable
              caption={name}
              columns={["Used", "Team"]}
              rows={rows.filter((r) => r.count > 0).map((r) => ({ ...r, values: [formatCount(r.count), formatShare(r.share)] }))}
            />
          )}
        </div>
      ) : (
        <p className="mt-3 text-sm">No early abilities with a reliable position.</p>
      )}
    </div>
  );
}

function asGap(r: Compared): MapSquare {
  const points = Math.round(Math.abs(r.gap) * 100);
  return {
    ...r,
    label: points === 0 ? "" : `${r.gap > 0 ? "+" : "\u2212"}${points}`,
    tint: r.gap / FULL_GAP,
    detail: `Team ${formatShare(r.share)} (${formatCount(r.count)} used), league ${formatShare(r.leagueShare)}`,
  };
}

function asShare(r: Compared): MapSquare {
  return {
    ...r,
    label: `${Math.round(r.share * 100)}%`,
    tint: r.share / FULL_SHARE,
    detail: `${formatShare(r.share)} of the team's early abilities (${formatCount(r.count)} used)`,
  };
}
