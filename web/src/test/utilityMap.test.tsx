import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { UtilityMap } from "../components/UtilityMap";
import type { LeagueMap, TeamFile } from "../data/types";
import { frameOf } from "../lib/grid";
import { hasVerdict } from "../lib/rank";
import { readData } from "./files";

it("hides the comparison only on the side without enough data", () => {
  const map = "lanternfall";
  const file = readData<TeamFile>("teams/s1.json");
  const league = readData<LeagueMap>(`maps/${map}.json`);
  const tendencies = file.tendencies
    .filter((t) => t.map === map)
    .filter(hasVerdict)
    .map((t) =>
      t.side === "defence"
        ? { ...t, verdict: "Not enough data" as const, reason: "few team rounds" as const, expected_gap: null, matching_rounds: null, rounds_to_review: [] as const }
        : t,
    );
  render(<UtilityMap team={file.maps.find((m) => m.map === map)!} league={league} frame={frameOf(league)} cellSize={20} tendencies={tendencies} />);
  expect(screen.getByLabelText("Attack: early utility").querySelector("canvas")).toBeTruthy();
  const defence = screen.getByLabelText("Defence: early utility");
  expect(defence.querySelector("canvas")).toBeNull();
  expect(defence.textContent).toContain("Not enough data");
});
