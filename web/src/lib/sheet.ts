import type { ContextTendency, Index, Proof, TeamFile, UnjudgedTendency, VerdictMeasure } from "../data/types";
import {
  formatAverage, formatCount, formatDate, formatGap, formatPercent, mapName, matchingLabel, measureLabel, plural, REASON, roundMoment, roundsNoun,
  roundValue, SIDE, tendencyTitle, warningText,
} from "./format";
import { isContext, rank, type VerdictTendency } from "./rank";
import { type ResponseOption, responsesFor, WATCH_NOTE } from "./responses";

/** Fewer rounds than on the cards, so the brief fits on one page. */
export const roundsOnSheet = (items: number) => (items > 2 ? 2 : 3);

export interface SheetItem {
  readonly title: string;
  readonly verdict: "Prepare" | "Watch";
  readonly facts: readonly string[];
  readonly warnings: readonly string[];
  readonly responsesNote: string | null;
  readonly responses: readonly ResponseOption[];
  readonly roundsNote: string | null;
  readonly rounds: readonly string[];
}

/** The one-page brief as plain text parts. The screen, the print and the Markdown all use these. */
export interface Sheet {
  readonly title: string;
  readonly dates: string;
  readonly summary: string;
  readonly items: readonly SheetItem[];
  /** One line each for tendencies that need no preparation. */
  readonly rest: readonly string[];
  readonly timing: readonly string[];
}

export function prepareSummary(cards: readonly VerdictTendency[]): string {
  const prepare = cards.filter((t) => t.verdict === "Prepare").length;
  return prepare === 0
    ? "Nothing here is reliable enough to prepare for."
    : `${plural(prepare, "tendency", "tendencies")} to prepare for.`;
}

export function buildSheet(index: Index, proof: Proof, team: TeamFile, map: string): Sheet {
  const here = team.tendencies.filter((t) => t.map === map);
  const cards = rank(here, proof.cutoffs);
  const focus = cards.filter(needsAnswer);
  return {
    title: `${team.name} on ${mapName(map)}`,
    dates: `Last match ${formatDate(team.newest_match)}. Data up to ${formatDate(index.newest_match)}.`,
    summary: prepareSummary(cards),
    items: focus.map((t) => sheetItem(t, proof, roundsOnSheet(focus.length))),
    rest: cards.filter((t) => !needsAnswer(t)).map((t) => restLine(t, proof)),
    timing: here.filter(isContext).map((t) => timingLine(t, index)),
  };
}

type Focus = Exclude<VerdictTendency, UnjudgedTendency>;
const needsAnswer = (t: VerdictTendency): t is Focus => t.verdict === "Prepare" || t.verdict === "Watch";

function sheetItem(t: Focus, proof: Proof, most: number): SheetItem {
  const rounds = t.rounds_to_review.slice(0, most);
  const record = trackRecord(t, proof);
  return {
    title: heading(t),
    verdict: t.verdict === "Prepare" ? "Prepare" : "Watch",
    facts: [
      `${averages(t)} Raw gap ${formatGap(t.measure, t.raw_gap)}, expected next match ${formatGap(t.measure, t.expected_gap)} (estimate).`,
      `${REASON[t.reason]}${record === null ? "" : ` ${record}`}`,
    ],
    warnings: t.warnings.map((w) => Object.values(warningText(t, w)).join(" ")),
    responsesNote: t.verdict === "Watch" ? WATCH_NOTE : null,
    responses: responsesFor(t),
    roundsNote:
      rounds.length === 0 || t.matching_rounds === null
        ? null
        : `${matchingLabel(t.measure, t.raw_gap)} in ${formatCount(t.matching_rounds)} of ${plural(t.team_rounds, roundsNoun(t.measure))}. Newest examples, picked because they fit:`,
    rounds: rounds.map(
      (r) =>
        `Round ${r.round} at ${r.score}\u2013${r.opponent_score} vs ${r.opponent}, ${r.event}, ${formatDate(r.date)}. ${roundValue(t.measure, r)}. ${roundMoment(r)}.`,
    ),
  };
}

const heading = (t: VerdictTendency) => `${SIDE[t.side]}: ${tendencyTitle(t)}`;

const UNIT: Record<VerdictMeasure, string> = { operator: "of full buys", early_abilities: "abilities per round" };

function averages(t: Focus): string {
  const { measure } = t;
  return `${formatAverage(measure, t.team_average)} ${UNIT[measure]} over ${plural(t.team_rounds, roundsNoun(measure))}. League: ${formatAverage(measure, t.league_average)} over ${formatCount(t.league_rounds)}.`;
}

/** How the same verdict did in the hold-out test, always next to luck. */
export function trackRecord(t: VerdictTendency, proof: Proof): string | null {
  const score = proof.verdicts.find((v) => v.measure === t.measure && v.side === t.side && v.verdict === t.verdict);
  if (!score) return null;
  return `In our test, ${t.verdict} verdicts of this kind repeated in ${formatPercent(score.repeated)} of ${plural(score.cases, "later case")} (by luck: ${formatPercent(score.by_luck)}).`;
}

function restLine(t: VerdictTendency, proof: Proof): string {
  if (t.verdict !== "Not enough data") return `${heading(t)}. ${t.verdict}. ${REASON[t.reason]} ${averages(t)}`;
  const own = plural(t.team_rounds, roundsNoun(t.measure));
  return t.reason === "few team rounds"
    ? `${heading(t)}. Not enough data: ${own} of this team, and a verdict needs ${proof.min_rounds}.`
    : `${heading(t)}. Not enough data: the league has only ${formatCount(t.league_rounds)} here. This team has ${own}.`;
}

function timingLine(t: ContextTendency, index: Index): string {
  const label = measureLabel(index.measures, t.measure);
  const league = t.league_average === null ? "too few rounds" : formatAverage(t.measure, t.league_average);
  return `${SIDE[t.side]}: ${label} ${formatAverage(t.measure, t.team_average)} over ${plural(t.team_rounds, "round")} (league: ${league})`;
}
