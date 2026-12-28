import type { Cutoff, Tendency, UnjudgedTendency, Verdict } from "../data/types";
import { formatAverage, formatCount, formatGap, plural, roundsNoun, SIDE, tendencyTitle } from "../lib/format";
import type { VerdictTendency } from "../lib/rank";
import { GapBars } from "./GapBars";
import { RoundsToReview } from "./RoundsToReview";

const BADGE: Record<Verdict, string> = {
  Prepare: "border-accent bg-accent text-on-accent",
  Watch: "border-accent text-ink",
  Ignore: "border-line text-muted",
  "Not enough data": "border-dashed border-muted text-muted",
};

const REASON: Record<Exclude<VerdictTendency["reason"], UnjudgedTendency["reason"]>, string> = {
  "likely to repeat": "Likely to repeat next match.",
  uncertain: "Noticeable, but it may or may not repeat.",
  "expected to fade": "The raw gap looks noticeable, but gaps like this repeated little more often than luck.",
  "close to the league average": "Close to the league average.",
};

interface Props {
  readonly tendency: VerdictTendency;
  readonly cutoff: Cutoff | undefined;
  readonly minRounds: number;
  readonly scale: number;
}

export function TendencyCard({ tendency: t, cutoff, minRounds, scale }: Props) {
  const title = `${SIDE[t.side]}: ${tendencyTitle(t)}`;
  return (
    <article aria-label={title} className="rounded-lg border border-line bg-surface p-4 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 className="text-lg font-semibold">{title}</h3>
        <span className={`rounded border px-2 py-0.5 text-sm font-semibold ${BADGE[t.verdict]}`}>{t.verdict}</span>
      </div>
      {t.verdict === "Not enough data" ? (
        <NotEnough tendency={t} minRounds={minRounds} />
      ) : (
        <>
          <p className="mt-1 text-sm">
            {REASON[t.reason]}
            {t.verdict === "Watch" && cutoff?.prepare === null && (
              <> Watch is the highest verdict here: no gap of this kind repeated reliably enough for Prepare.</>
            )}
          </p>
          <p className="my-3 text-sm">
            <strong>{formatAverage(t.measure, t.team_average)}</strong> {perRound(t)} over{" "}
            <strong>{plural(t.team_rounds, roundsNoun(t.measure))}</strong>. League:{" "}
            {formatAverage(t.measure, t.league_average)} over {formatCount(t.league_rounds)}.
          </p>
          <GapBars tendency={t} scale={scale} />
        </>
      )}
      <Warnings tendency={t} />
      {t.verdict !== "Not enough data" && <RoundsToReview tendency={t} />}
    </article>
  );
}

const perRound = (t: Tendency) => (t.measure === "operator" ? "of full buys" : "abilities per round");

function NotEnough({ tendency: t, minRounds }: { readonly tendency: UnjudgedTendency; readonly minRounds: number }) {
  return (
    <p className="mt-1 text-sm">
      {t.reason === "few team rounds" ? (
        <>
          Only <strong>{plural(t.team_rounds, roundsNoun(t.measure))}</strong> of this team. A verdict needs at least{" "}
          {minRounds}.
        </>
      ) : (
        <>
          The whole league has too few rounds here to compare with ({formatCount(t.league_rounds)}). This team has{" "}
          <strong>{plural(t.team_rounds, roundsNoun(t.measure))}</strong>.
        </>
      )}
      {t.raw_gap !== null && <> The raw gap so far is {formatGap(t.measure, t.raw_gap)}, which is too early to trust.</>}
    </p>
  );
}

function Warnings({ tendency: t }: { readonly tendency: VerdictTendency }) {
  if (t.warnings.length === 0) return null;
  return (
    <ul className="mt-3 space-y-1 text-sm">
      {t.warnings.map((w) => (
        <li key={w}>
          <span aria-hidden="true">&#9888; </span>
          {w === "roster has changed" ? (
            <>
              <strong>Roster has changed.</strong> On average {t.shared_players.toFixed(1)} of the latest five players
              took part in these rounds.
            </>
          ) : (
            <>
              <strong>Evidence is old.</strong> These rounds are {plural(Math.round(t.evidence_age_days), "day")} old on
              average.
            </>
          )}
        </li>
      ))}
    </ul>
  );
}
