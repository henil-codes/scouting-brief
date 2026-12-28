import type { Index, LeagueMap, Proof, TeamFile, VerdictMeasure } from "../data/types";
import type { Loaded } from "../data/useJson";
import { formatDate, mapName, plural } from "../lib/format";
import { frameOf } from "../lib/grid";
import { cutoffFor, isContext, rank, type VerdictTendency } from "../lib/rank";
import { OperatorProfile } from "./OperatorProfile";
import { TendencyCard } from "./TendencyCard";
import { TimingContext } from "./TimingContext";
import { UtilityMap } from "./UtilityMap";

interface Props {
  readonly index: Index;
  readonly proof: Proof;
  readonly team: TeamFile;
  readonly map: string;
  readonly league: Loaded<LeagueMap>;
}

/** Everything about one opponent on one map. */
export function Brief({ index, proof, team, map, league }: Props) {
  const here = team.tendencies.filter((t) => t.map === map);
  const cards = rank(here, proof.cutoffs);
  const prepare = cards.filter((t) => t.verdict === "Prepare").length;
  return (
    <>
      <section aria-labelledby="tendencies" className="mt-8">
        <h2 id="tendencies" className="text-xl font-semibold">
          {team.name} on {mapName(map)}
        </h2>
        <p className="mt-1 text-sm text-muted">
          {prepare === 0
            ? "Nothing here is reliable enough to prepare for."
            : `${plural(prepare, "tendency", "tendencies")} to prepare for.`}{" "}
          Last match {formatDate(team.newest_match)}. Data up to {formatDate(index.newest_match)}.
        </p>
        <div className="mt-4 space-y-4">
          {cards.map((t) => (
            <TendencyCard
              key={`${team.id}-${map}-${t.side}-${t.measure}`}
              tendency={t}
              cutoff={cutoffFor(t, proof.cutoffs)}
              minRounds={proof.min_rounds}
              scale={largestGap(team, t.measure)}
            />
          ))}
        </div>
      </section>
      <Places key={`${team.id}-${map}`} index={index} team={team} map={map} league={league} cards={cards} />
      <TimingContext tendencies={here.filter(isContext)} measures={index.measures} />
    </>
  );
}

interface PlacesProps extends Pick<Props, "index" | "team" | "map" | "league"> {
  readonly cards: readonly VerdictTendency[];
}

/** The two sections that need the league's map file. Without it the cards still work. */
function Places({ index, team, map, league, cards }: PlacesProps) {
  const totals = team.maps.find((m) => m.map === map);
  if (!totals) return null;
  if (league.status !== "ready")
    return (
      <p role={league.status === "failed" ? "alert" : "status"} className="mt-10 text-muted">
        {league.status === "failed" ? "The map file could not be loaded, so there are no map views." : "Loading the map\u2026"}
      </p>
    );
  const frame = frameOf(league.data);
  return (
    <>
      <OperatorProfile team={totals} frame={frame} tendencies={cards} />
      <UtilityMap team={totals} league={league.data} frame={frame} cellSize={index.cell_size_m} tendencies={cards} />
    </>
  );
}

/** Over all maps of the team, so the bars keep their scale when the map changes. */
function largestGap(team: TeamFile, measure: VerdictMeasure): number {
  const gaps = team.tendencies.map((t) =>
    t.measure === measure && t.expected_gap !== null ? Math.max(Math.abs(t.raw_gap), Math.abs(t.expected_gap)) : 0,
  );
  return Math.max(0, ...gaps);
}
