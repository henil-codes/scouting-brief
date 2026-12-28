import { describe, expect, it } from "vitest";
import type { Cell, CellCounts, LeagueMap } from "../data/types";
import { formatShareGap } from "../lib/format";
import { compare, frameOf, notDrawn, place } from "../lib/grid";

const counts = (cells: [x: number, y: number, count: number][], unlocated = 0): CellCounts => {
  const located = cells.reduce((n, c) => n + c[2], 0);
  return { total: located + unlocated, located, cells: cells.map(([x, y, count]): Cell => ({ x, y, count })) };
};
const league = (abilities: CellCounts, kills = counts([])): LeagueMap => {
  const side = { rounds: 100, full_buy_rounds: 60, operator_rounds: 20, operator_kills: kills, early_abilities: abilities };
  return { map: "lanternfall", attack: side, defence: { ...side, early_abilities: counts([]), operator_kills: counts([]) } };
};

describe("frameOf", () => {
  it("draws x upwards and y to the right, so the map is not mirrored", () => {
    const frame = frameOf(league(counts([[0, 0, 5], [1, 0, 5], [0, 1, 5]])));
    expect([frame.rows, frame.columns]).toEqual([2, 2]);
    expect(frame.squares.get("1,0")).toEqual({ row: 1, column: 1 });
    expect(frame.squares.get("0,1")).toEqual({ row: 2, column: 2 });
  });

  it("leaves out stray positions, keeps corners that touch, and uses the kills too", () => {
    const frame = frameOf(league(counts([[-26, 0, 1], [0, 0, 50], [1, 1, 3]]), counts([[2, 2, 1]])));
    expect([...frame.squares.keys()].sort()).toEqual(["0,0", "1,1", "2,2"]);
  });

  it("keeps the group with the most events, not the most squares", () => {
    const frame = frameOf(league(counts([[9, 9, 1], [9, 10, 1], [9, 11, 1], [0, 0, 50]])));
    expect([...frame.squares.keys()]).toEqual(["0,0"]);
  });

  it("copes with a map without events", () => expect(frameOf(league(counts([]))).rows).toBe(0));
});

describe("place and compare", () => {
  const all = counts([[0, 0, 60], [0, 1, 30], [1, 0, 10], [40, 40, 0]]);
  const frame = frameOf(league(all));

  it("divides by the located events, not by the total", () => {
    const team = counts([[0, 0, 8], [0, 1, 2]], 10);
    expect(place(team, frame).map((s) => s.share)).toEqual([0.8, 0.2]);
    expect(notDrawn(team, frame)).toBe(10);
  });

  it("counts stray positions as not drawn", () => expect(notDrawn(counts([[0, 0, 3], [40, 40, 2]]), frame)).toBe(2));

  it("includes places the team never used", () => {
    const rows = compare(counts([[0, 0, 5], [0, 1, 5]]), all, frame);
    expect(rows.map((r) => [r.row, r.column, r.count, Number(r.gap.toFixed(2))])).toEqual([
      [1, 1, 0, -0.1],
      [2, 1, 5, -0.1],
      [2, 2, 5, 0.2],
    ]);
  });

  it("does not divide by zero", () => {
    expect(compare(counts([], 3), all, frame).every((r) => r.share === 0)).toBe(true);
  });
});

it("signs share gaps, but not zero", () => {
  expect([0.031, -0.031, -0.0001].map(formatShareGap)).toEqual(["+3.1 pts", "\u22123.1 pts", "0.0 pts"]);
});
