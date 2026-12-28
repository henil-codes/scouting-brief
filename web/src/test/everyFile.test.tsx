/**
 * Renders every opponent on every map and compares the screen with the files. `npm test` uses the
 * made-up data and `npm run test:real` the local match data. Failures name only a team id, map and
 * check, so no match data ends up in a log.
 */
import { cleanup, render } from "@testing-library/react";
import { expect, it } from "vitest";
import { Brief } from "../components/Brief";
import type { Index, Proof, TeamFile } from "../data/types";
import { formatCount, formatGap, teamLabels } from "../lib/format";
import { cutoffFor, hasVerdict } from "../lib/rank";
import { readData } from "./files";

const index = readData<Index>("index.json");
const proof = readData<Proof>("proof.json");
const ORDER = ["Prepare", "Watch", "Ignore", "Not enough data"];

it("gives every opponent its own name in the picker", () => {
  expect(new Set(teamLabels(index.teams).values()).size).toBe(index.teams.length);
});

it("shows every tendency of every opponent and map", { timeout: 60_000 }, () => {
  const problems: string[] = [];
  let shown = 0;
  let total = 0;
  for (const entry of index.teams) {
    const team = readData<TeamFile>(`teams/${entry.id}.json`);
    total += team.tendencies.length;
    if (team.name !== entry.name) problems.push(`${entry.id}: name differs from the index`);
    for (const { map } of entry.maps) {
      const check = (ok: boolean, what: string) => ok || problems.push(`${entry.id} ${map}: ${what}`);
      const here = team.tendencies.filter((t) => t.map === map);
      const verdicts = here.filter(hasVerdict);
      const { container } = render(<Brief index={index} proof={proof} team={team} map={map} />);
      const text = container.textContent ?? "";
      const cards = [...container.querySelectorAll("article")];
      const rows = container.querySelectorAll("tbody tr");
      shown += cards.length + rows.length;

      check(!/NaN|undefined|null|Infinity|Invalid/.test(text.replaceAll(team.name, "")), "broken value on screen");
      check(cards.length === verdicts.length, "number of cards");
      check(rows.length === here.length - verdicts.length, "number of timing rows");
      check(verdicts.every((t) => cutoffFor(t, proof.cutoffs)), "no cut-off to rank by");
      const order = cards.map((c) => ORDER.indexOf(c.querySelector("h3 + span")?.textContent ?? ""));
      check(order.every((o, i) => o >= 0 && o >= (order[i - 1] ?? 0)), "order of the verdicts");

      for (const t of verdicts) {
        const what = `${t.side} ${t.measure}`;
        const words = t.measure === "operator" ? /operator/i : /abilities/i;
        const card = cards.find((c) => {
          const title = c.querySelector("h3")?.textContent ?? "";
          return title.toLowerCase().startsWith(t.side) && words.test(title);
        });
        const content = card?.textContent ?? "";
        check(content.includes(t.verdict), `${what}: verdict`);
        check(content.includes(`${formatCount(t.team_rounds)} `), `${what}: sample size`);
        check(card?.querySelectorAll("li.grid").length === t.rounds_to_review.length, `${what}: rounds to review`);
        for (const w of ["roster has changed", "evidence is old"] as const)
          check(content.toLowerCase().includes(`${w}.`) === t.warnings.includes(w), `${what}: warning "${w}"`);
        if (t.expected_gap === null) check(!content.includes("Expected next match"), `${what}: expected gap without a verdict`);
        else
          check(
            content.includes(formatGap(t.measure, t.raw_gap)) && content.includes(formatGap(t.measure, t.expected_gap)),
            `${what}: both gaps`,
          );
      }
      cleanup();
    }
  }
  expect(problems.slice(0, 10)).toEqual([]);
  expect(shown).toBe(total);
});
