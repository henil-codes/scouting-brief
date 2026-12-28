import type { Index, Proof, TeamFile, VerdictMeasure } from "../data/types";
import { formatDate, mapName, plural } from "../lib/format";
import { cutoffFor, isContext, rank } from "../lib/rank";
import { TendencyCard } from "./TendencyCard";
import { TimingContext } from "./TimingContext";

interface Props {
  readonly index: Index;
  readonly proof: Proof;
  readonly team: TeamFile;
  readonly map: string;
}

/** Everything about one opponent on one map. */
export function Brief({ index, proof, team, map }: Props) {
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
      <TimingContext tendencies={here.filter(isContext)} measures={index.measures} />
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
