/**
 * The JSON files the app reads. `python -m pipeline.export` writes them to `public/data/` from the
 * match data, and `fixtures/synthetic/` holds a made-up set with the same layout:
 *
 *   index.json        Index       what there is to choose from
 *   proof.json        Proof       how often the verdicts held up on later matches
 *   maps/{map}.json   LeagueMap   league totals, to compare a team with
 *   teams/{id}.json   TeamFile    one opponent
 *
 * They hold totals, grouped map cells and round references. There are no exact positions and no
 * player names. `pipeline/export/schema.py` is the Python side: change both together, then run
 * `python scripts/check_types.py`.
 *
 * Dates are YYYY-MM-DD in UTC. Shares run from 0 to 1. Numbers are rounded to 4 decimals.
 */

export type Side = "attack" | "defence";

/** Verdicts exist only for these two. Timing is context. */
export type VerdictMeasure = "operator" | "early_abilities";
export type TimingMeasure = "first_kill_time" | "plant_time";
export type MeasureId = VerdictMeasure | TimingMeasure;

export type Verdict = "Prepare" | "Watch" | "Ignore" | "Not enough data";

// --- index.json ---

export interface Index {
  /** True for the made-up files. The app must say so on screen. */
  readonly synthetic: boolean;
  /** Date of the newest match in the data. Evidence age is counted back from here. */
  readonly newest_match: string;
  /** Width of one square map cell, in metres. */
  readonly cell_size_m: number;
  readonly measures: readonly Measure[];
  /** Rounds played on each map by the whole league. */
  readonly maps: readonly MapRounds[];
  /** Sorted by name. Two teams can share a name, so use `id` as the key. */
  readonly teams: readonly TeamEntry[];
  /** For first-time visitors: something to prepare for next to a large gap that is expected to fade. */
  readonly example: Example | null;
}

export interface Example {
  readonly team: string;
  readonly map: string;
}

export interface Measure {
  readonly id: MeasureId;
  readonly label: string;
  readonly unit: string;
  /** False for timing, which is context only. */
  readonly verdict: boolean;
}

export interface MapRounds {
  readonly map: string;
  readonly rounds: number;
}

export interface TeamEntry {
  readonly id: string;
  readonly name: string;
  readonly newest_match: string;
  readonly maps: readonly MapRounds[];
}

// --- teams/{id}.json ---

export interface TeamFile {
  readonly id: string;
  /** The team's name in its newest match. */
  readonly name: string;
  readonly newest_match: string;
  readonly tendencies: readonly Tendency[];
  /** The team's own totals, for the Operator profile and the utility map. */
  readonly maps: readonly MapTotals[];
}

/** Check `verdict` to tell the three kinds apart. */
export type Tendency = JudgedTendency | UnjudgedTendency | ContextTendency;

interface TendencyBase {
  readonly map: string;
  readonly side: Side;
  /** Average over `team_rounds`: a share for Operator use, a count for abilities, seconds for timing. */
  readonly team_average: number;
  /** Sample size. Always show it. For Operator use it counts full-buy rounds only. */
  readonly team_rounds: number;
  /** Includes this team's own rounds. Counted once per team per round. */
  readonly league_rounds: number;
  /** How many of the latest five players took part, on average, in the rounds used as evidence. */
  readonly shared_players: number;
  /** Average age of the evidence. */
  readonly evidence_age_days: number;
  readonly warnings: readonly ("roster has changed" | "evidence is old")[];
}

export interface JudgedTendency extends TendencyBase {
  readonly measure: VerdictMeasure;
  readonly verdict: "Prepare" | "Watch" | "Ignore";
  readonly reason: "likely to repeat" | "uncertain" | "expected to fade" | "close to the league average";
  readonly league_average: number;
  /** Team average minus league average. Below 0 means the team does it less than others. */
  readonly raw_gap: number;
  /** The smaller gap to expect next match. An estimate, so label it as one. */
  readonly expected_gap: number;
  /**
   * How many of `team_rounds` were on the same side of the league average as the gap.
   * Null when the raw gap is too small to be worth showing examples of.
   */
  readonly matching_rounds: number | null;
  /**
   * Up to 8 of the matching rounds, newest first. They are examples picked because they fit the
   * habit, not a fair sample, so show `matching_rounds` out of `team_rounds` beside them.
   */
  readonly rounds_to_review: readonly ReviewRound[];
}

export interface UnjudgedTendency extends TendencyBase {
  readonly measure: VerdictMeasure;
  readonly verdict: "Not enough data";
  readonly reason: "few team rounds" | "few league rounds";
  /** Null when the league itself has too few rounds here. */
  readonly league_average: number | null;
  readonly raw_gap: number | null;
  readonly expected_gap: null;
  readonly matching_rounds: null;
  readonly rounds_to_review: readonly [];
}

export interface ContextTendency extends TendencyBase {
  readonly measure: TimingMeasure;
  readonly verdict: null;
  readonly reason: null;
  readonly league_average: number | null;
  readonly raw_gap: number | null;
  readonly expected_gap: null;
  readonly matching_rounds: null;
  readonly rounds_to_review: readonly [];
}

/** Enough to find the round in a recording. The map and side are those of the tendency. */
export interface ReviewRound {
  readonly date: string;
  readonly event: string;
  /** The opponent's name at the time. */
  readonly opponent: string;
  /** Round number on the map, without void rounds. */
  readonly round: number;
  /** Rounds won before this one started. */
  readonly score: number;
  readonly opponent_score: number;
  /** 1 or 0 for an Operator held or not. The number of early abilities otherwise. */
  readonly value: number;
  /** What happens at `seconds`. Both are null when there is no such moment: watch from the start. */
  readonly moment: "first Operator kill" | "first early ability" | null;
  /** Seconds after the buy phase ends. */
  readonly seconds: number | null;
}

// --- maps/{map}.json, and `maps` in a team file ---

export interface MapTotals {
  readonly map: string;
  readonly attack: SideTotals;
  readonly defence: SideTotals;
}

/** The same totals for the whole league, this team included. */
export type LeagueMap = MapTotals;

export interface SideTotals {
  readonly rounds: number;
  readonly full_buy_rounds: number;
  /** Full-buy rounds in which the team held at least one Operator. */
  readonly operator_rounds: number;
  /** Where the killer stood, in all rounds, not only full buys. */
  readonly operator_kills: CellCounts;
  /** Where abilities were used from in the first 20 seconds. Not where they landed. */
  readonly early_abilities: CellCounts;
}

export interface CellCounts {
  readonly total: number;
  /** How many had a reliable position. The cells add up to this, so divide by it for shares. */
  readonly located: number;
  /** Only cells with a count. */
  readonly cells: readonly Cell[];
}

/** A square of the grid: `x` and `y` are cell numbers and can be negative. Not a position. */
export interface Cell {
  readonly x: number;
  readonly y: number;
  readonly count: number;
}

// --- proof.json ---

/** Everything was chosen on the earlier matches and scored once on the later ones. */
export interface Proof {
  readonly earlier_matches: number;
  readonly later_matches: number;
  /** Below this many team rounds the verdict is "Not enough data". */
  readonly min_rounds: number;
  /** How often Prepare was meant to repeat. Show it next to how often it did. */
  readonly prepare_target: number;
  readonly cutoffs: readonly Cutoff[];
  readonly predictions: readonly Prediction[];
  readonly verdicts: readonly VerdictScore[];
  readonly comparison: Comparison | null;
}

export interface Cutoff {
  readonly measure: VerdictMeasure;
  readonly side: Side;
  /** How many rounds at the league average are mixed into the team's own record. */
  readonly k: number;
  /** Smallest raw gap worth a coach's time. A judgement, not a statistic. */
  readonly noticeable: number;
  /** Smallest expected gap for Prepare. Null: no gap was reliable enough, so Watch at most. */
  readonly prepare: number | null;
  /** Expected gaps below this are Ignore. */
  readonly ignore: number;
}

/** Percent less error than guessing the league average for everyone. Below 0 is worse. */
export interface Prediction {
  readonly measure: MeasureId;
  readonly side: Side;
  readonly k: number;
  /** Guessing the team's own past average. */
  readonly raw: number;
  /** Guessing the team's past mixed with the league average. */
  readonly blended: number;
  readonly rounds: number;
  readonly cases: number;
}

export interface VerdictScore {
  readonly measure: VerdictMeasure;
  readonly side: Side;
  readonly verdict: Verdict;
  readonly cases: number;
  /** Share of cases on the same side of the league average again in the next match. */
  readonly repeated: number;
  /** 95% range for `repeated`. */
  readonly likely_range: readonly [low: number, high: number];
  /** The share luck alone would give. Not always half. */
  readonly by_luck: number;
  /** Average sizes, ignoring direction. */
  readonly raw_gap: number;
  readonly expected_gap: number | null;
  /** Counts as negative when the habit reversed. */
  readonly next_gap: number;
}

/** Prepare against believing every noticeable raw gap, whatever its sample size. */
export interface Comparison {
  readonly prepare_cases: number;
  readonly prepare_repeated: number;
  readonly any_gap_cases: number;
  readonly any_gap_repeated: number;
}
