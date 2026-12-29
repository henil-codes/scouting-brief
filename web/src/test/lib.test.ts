import { describe, expect, it } from "vitest";
import type { Cutoff, JudgedTendency, ReviewRound, UnjudgedTendency } from "../data/types";
import { formatAverage, formatClock, formatDate, formatGap, plural, roundMoment, roundValue, teamLabels, tendencyTitle } from "../lib/format";
import { rank } from "../lib/rank";
import { parseSelection, selectionHash } from "../lib/selection";

const judged = (over: Partial<JudgedTendency>): JudgedTendency => ({
  map: "lanternfall", side: "attack", measure: "operator", verdict: "Prepare", reason: "likely to repeat",
  team_average: 0.5, team_rounds: 50, league_average: 0.3, league_rounds: 500, raw_gap: 0.2, expected_gap: 0.15,
  shared_players: 5, evidence_age_days: 10, warnings: [], matching_rounds: 25, rounds_to_review: [], ...over,
});
const unjudged = (rounds: number): UnjudgedTendency => ({
  ...judged({}), verdict: "Not enough data", reason: "few team rounds", team_rounds: rounds, expected_gap: null,
  matching_rounds: null, rounds_to_review: [],
});
const cutoffs: Cutoff[] = (["attack", "defence"] as const).flatMap((side) => [
  { measure: "operator" as const, side, k: 20, noticeable: 0.1, prepare: 0.12, ignore: 0 },
  { measure: "early_abilities" as const, side, k: 20, noticeable: 0.5, prepare: 0.5, ignore: 0.4 },
]);
const round: ReviewRound = {
  date: "2030-01-05", event: "Synthetic Cup", opponent: "Copper Umbrellas", round: 3, score: 1, opponent_score: 1,
  value: 1, moment: null, seconds: null,
};

describe("rank", () => {
  it("puts the verdict before the size of the gap", () => {
    const list = [
      unjudged(5),
      judged({ verdict: "Ignore", reason: "expected to fade", expected_gap: 0.9 }),
      judged({ verdict: "Watch", reason: "uncertain", expected_gap: 0.5 }),
      judged({ expected_gap: 0.12 }),
    ];
    expect(rank(list, cutoffs).map((t) => t.verdict)).toEqual(["Prepare", "Watch", "Ignore", "Not enough data"]);
  });

  it("compares measures by what is noticeable, not by the plain number", () => {
    const operator = judged({ expected_gap: -0.3 }); // 3 times noticeable
    const abilities = judged({ measure: "early_abilities", expected_gap: 0.6 }); // 1.2 times
    expect(rank([abilities, operator], cutoffs)).toEqual([operator, abilities]);
  });

  it("puts the larger sample first when there is no verdict", () => {
    expect(rank([unjudged(4), unjudged(18)], cutoffs).map((t) => t.team_rounds)).toEqual([18, 4]);
  });

  it("leaves out timing", () => {
    const timing = { ...unjudged(9), measure: "plant_time" as const, verdict: null, reason: null };
    expect(rank([timing], cutoffs)).toEqual([]);
  });
});

describe("format", () => {
  it("signs gaps, but not zero", () => {
    expect(formatGap("operator", 0.274)).toBe("+27 pts");
    expect(formatGap("early_abilities", -0.921)).toBe("\u22120.92 abilities");
    expect(formatGap("first_kill_time", -1.26)).toBe("\u22121.3 s");
    expect(formatGap("operator", -0.004)).toBe("0 pts");
  });

  it("uses the unit of the measure", () => {
    expect(formatAverage("operator", 0.356)).toBe("36%");
    expect(formatAverage("early_abilities", 5.361)).toBe("5.36");
    expect(formatAverage("plant_time", 48.04)).toBe("48.0 s");
  });

  it("rounds times down and pads seconds", () => {
    expect(formatClock(2.8)).toBe("0:02");
    expect(formatClock(64.9)).toBe("1:04");
  });

  it("does not shift dates with the time zone", () => expect(formatDate("2030-01-05")).toBe("5 Jan 2030"));

  it("handles one and many", () => {
    expect(plural(1, "round")).toBe("1 round");
    expect(plural(1200, "tendency", "tendencies")).toBe("1,200 tendencies");
  });

  it("describes a round to review", () => {
    expect(roundMoment(round)).toBe("Watch from the start");
    expect(roundMoment({ ...round, moment: "first Operator kill", seconds: 34.2 })).toBe("First Operator kill at 0:34");
    expect(roundValue("operator", { ...round, value: 0 })).toBe("No Operator held");
    expect(roundValue("early_abilities", round)).toBe("1 early ability");
  });

  it("names a direction only when the gap is noticeable and judged", () => {
    expect(tendencyTitle(judged({}))).toContain("more often");
    expect(tendencyTitle(judged({ raw_gap: -0.2 }))).toContain("less often");
    expect(tendencyTitle(judged({ verdict: "Ignore", reason: "close to the league average" }))).toBe("Operator use on full buys");
    expect(tendencyTitle(unjudged(5))).toBe("Operator use on full buys");
  });

  it("tells apart teams that share a name", () => {
    const team = (id: string, name: string, newest_match: string) => ({ id, name, newest_match, maps: [] });
    const labels = teamLabels([team("1", "Owls", "2030-01-05"), team("2", "Owls", "2030-02-05"), team("3", "Kites", "2030-01-05")]);
    expect([...labels.values()]).toEqual(["Owls (last match 5 Jan 2030)", "Owls (last match 5 Feb 2030)", "Kites"]);
  });
});

it("reads back the address it writes", () => {
  const chosen = { team: "a&b=c", map: "salt works", view: "brief" } as const;
  expect(parseSelection(selectionHash(chosen))).toEqual(chosen);
  expect(parseSelection("")).toEqual({ team: null, map: null, view: "cards" });
  expect(parseSelection("#view=other").view).toBe("cards");
});
