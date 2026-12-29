import type { JudgedTendency, Measure, MeasureId, ReviewRound, Side, TeamEntry, VerdictMeasure } from "../data/types";
import type { VerdictTendency } from "./rank";

export const SIDE: Record<Side, string> = { attack: "Attack", defence: "Defence" };

const DATE = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

export const formatDate = (date: string) => DATE.format(new Date(`${date}T00:00:00Z`));
export const formatCount = (n: number) => n.toLocaleString("en-US");
export const mapName = (map: string) => map.charAt(0).toUpperCase() + map.slice(1);
export const plural = (n: number, one: string, many = `${one}s`) => `${formatCount(n)} ${n === 1 ? one : many}`;

export function formatAverage(measure: MeasureId, value: number): string {
  if (measure === "operator") return `${Math.round(value * 100)}%`;
  if (measure === "early_abilities") return value.toFixed(2);
  return `${value.toFixed(1)} s`;
}

/** Always signed, except when it rounds to zero. */
export function formatGap(measure: MeasureId, gap: number): string {
  const size = Math.abs(gap);
  const [number, unit] =
    measure === "operator"
      ? [String(Math.round(size * 100)), "pts"]
      : measure === "early_abilities"
        ? [size.toFixed(2), "abilities"]
        : [size.toFixed(1), "s"];
  const sign = Number(number) === 0 ? "" : gap > 0 ? "+" : "\u2212";
  return `${sign}${number} ${unit}`;
}

/** The size of a gap, without a direction. */
export const formatSize = (measure: MeasureId, size: number) => formatGap(measure, size).replace("+", "");

export const formatPercent = (share: number, decimals = 0) => `${(share * 100).toFixed(decimals)}%`;

/** A share of all abilities, with one decimal because most squares hold a few percent. */
export const formatShare = (share: number) => `${(share * 100).toFixed(1)}%`;

export function formatShareGap(gap: number): string {
  const size = Math.abs(gap * 100).toFixed(1);
  return `${Number(size) === 0 ? "" : gap > 0 ? "+" : "\u2212"}${size} pts`;
}

/** Rounded down, so the reviewer never starts after the moment. */
export function formatClock(seconds: number): string {
  const whole = Math.max(0, Math.floor(seconds));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

/** For use inside a sentence. "Operator" keeps its capital. */
export function measureLabel(measures: readonly Measure[], id: MeasureId): string {
  const label = measures.find((m) => m.id === id)?.label ?? id;
  return label.startsWith("Operator") ? label : label.charAt(0).toLowerCase() + label.slice(1);
}

const TITLES: Record<VerdictMeasure, { more: string; less: string; neutral: string }> = {
  operator: {
    more: "Holds an Operator more often than the league",
    less: "Holds an Operator less often than the league",
    neutral: "Operator use on full buys",
  },
  early_abilities: {
    more: "Uses more abilities early than the league",
    less: "Uses fewer abilities early than the league",
    neutral: "Abilities used in the first 20 s",
  },
};

/** Names a direction only when there is a noticeable gap and enough rounds behind it. */
export function tendencyTitle(t: VerdictTendency): string {
  const titles = TITLES[t.measure];
  if (t.verdict === "Not enough data" || t.reason === "close to the league average") return titles.neutral;
  return t.raw_gap > 0 ? titles.more : titles.less;
}

export const REASON: Record<JudgedTendency["reason"], string> = {
  "likely to repeat": "Likely to repeat next match.",
  uncertain: "Noticeable, but it may or may not repeat.",
  "expected to fade": "The raw gap looks noticeable, but gaps like this repeated little more often than luck.",
  "close to the league average": "Close to the league average.",
};

export function warningText(t: VerdictTendency, warning: VerdictTendency["warnings"][number]) {
  return warning === "roster has changed"
    ? {
        lead: "Roster has changed.",
        detail: `On average ${t.shared_players.toFixed(1)} of the latest five players took part in these rounds.`,
      }
    : {
        lead: "Evidence is old.",
        detail: `These rounds are ${plural(Math.round(t.evidence_age_days), "day")} old on average.`,
      };
}

export const roundsNoun = (measure: MeasureId) => (measure === "operator" ? "full-buy round" : "round");

export function matchingLabel(measure: VerdictMeasure, rawGap: number): string {
  if (measure === "operator") return rawGap > 0 ? "An Operator was held" : "No Operator was held";
  return `${rawGap > 0 ? "More" : "Fewer"} early abilities than the league average`;
}

export function roundValue(measure: VerdictMeasure, round: ReviewRound): string {
  if (measure === "operator") return round.value > 0 ? "Operator held" : "No Operator held";
  return `${round.value} early ${round.value === 1 ? "ability" : "abilities"}`;
}

export function roundMoment(round: ReviewRound): string {
  if (round.moment === null || round.seconds === null) return "Watch from the start";
  return `${round.moment} at ${formatClock(round.seconds)}`.replace(/^f/, "F");
}

/** Two teams can share a name. Those get their last match date added, so a coach can tell them apart. */
export function teamLabels(teams: readonly TeamEntry[]): Map<string, string> {
  const seen = new Map<string, number>();
  for (const t of teams) seen.set(t.name, (seen.get(t.name) ?? 0) + 1);
  return new Map(
    teams.map((t) => [
      t.id,
      (seen.get(t.name) ?? 0) > 1 ? `${t.name} (last match ${formatDate(t.newest_match)})` : t.name,
    ]),
  );
}
