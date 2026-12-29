/**
 * Renders every opponent on every map and compares the screen with the files. `npm test` uses the
 * made-up data and `npm run test:real` the local match data. Failures name only a team id, map and
 * check, so no match data ends up in a log.
 */
import { cleanup, fireEvent, render } from "@testing-library/react";
import { expect, it } from "vitest";
import { Brief } from "../components/Brief";
import { BriefSheet } from "../components/BriefSheet";
import type { Index, LeagueMap, Proof, Side, TeamFile } from "../data/types";
import { formatCount, formatGap, SIDE } from "../lib/format";
import { toMarkdown } from "../lib/markdown";
import { cutoffFor, hasVerdict } from "../lib/rank";
import { responsesFor } from "../lib/responses";
import { buildSheet, roundsOnSheet, trackRecord } from "../lib/sheet";
import { readData } from "./files";

const index = readData<Index>("index.json");
const proof = readData<Proof>("proof.json");
const ORDER = ["Prepare", "Watch", "Ignore", "Not enough data"];

/** The first number column of a panel's table. */
const sum = (panel: Element) =>
  [...panel.querySelectorAll("tbody tr td:nth-child(2)")].reduce((n, td) => n + Number(td.textContent?.replaceAll(",", "")), 0);

/** Each part is its own test file, because Vitest runs files side by side. */
export const PARTS = 4;

export function checkPart(part: number) {
  it(`shows every tendency of every opponent and map, part ${part + 1} of ${PARTS}`, { timeout: 60_000 }, () => checkTeams(part));
}

function checkTeams(part: number) {
  const problems: string[] = [];
  let shown = 0;
  let total = 0;
  for (const entry of index.teams.filter((_, i) => i % PARTS === part)) {
    const team = readData<TeamFile>(`teams/${entry.id}.json`);
    total += team.tendencies.length;
    if (team.name !== entry.name) problems.push(`${entry.id}: name differs from the index`);
    for (const { map } of entry.maps) {
      const league = readData<LeagueMap>(`maps/${map}.json`);
      const check = (ok: boolean, what: string) => ok || problems.push(`${entry.id} ${map}: ${what}`);
      const here = team.tendencies.filter((t) => t.map === map);
      const verdicts = here.filter(hasVerdict);
      const { container } = render(<Brief index={index} proof={proof} team={team} map={map} league={{ status: "ready", data: league }} />);
      const text = container.textContent ?? "";
      const cards = [...container.querySelectorAll("article")];
      const rows = container.querySelectorAll("[aria-labelledby=timing] tbody tr");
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
        check(content.split("Assumes:").length - 1 === responsesFor(t).length, `${what}: responses`);
        const record = trackRecord(t, proof);
        check(
          t.verdict === "Not enough data" ? !content.includes("In our test") : record !== null && content.includes(record),
          `${what}: track record`,
        );
        if (t.expected_gap === null) check(!content.includes("Expected next match"), `${what}: expected gap without a verdict`);
        else
          check(
            content.includes(formatGap(t.measure, t.raw_gap)) && content.includes(formatGap(t.measure, t.expected_gap)),
            `${what}: both gaps`,
          );
      }

      const totals = team.maps.find((m) => m.map === map);
      check(totals !== undefined, "no map totals");
      const panel = (side: Side, name: string) => container.querySelector(`[aria-label="${SIDE[side]}: ${name}"]`)!;
      // Every event must be on the grid or counted as "not on the grid".
      const adds = (p: Element, counted: number) =>
        sum(p) + Number(/([\d,]+) not on the grid/.exec(p.textContent ?? "")?.[1]?.replaceAll(",", "") ?? 0) === counted;
      for (const side of ["attack", "defence"] as const) {
        if (!totals) continue;
        const own = totals[side];

        const operator = panel(side, "Operator profile");
        const held = verdicts.find((t) => t.measure === "operator" && t.side === side);
        check(adds(operator, own.operator_kills.total), `${side}: Operator kills add up`);
        check(
          held
            ? held.team_rounds === own.full_buy_rounds &&
                Math.abs(held.team_average - own.operator_rounds / own.full_buy_rounds) < 0.001 &&
                (operator.textContent ?? "").includes(`Held one in ${formatCount(own.operator_rounds)} of ${formatCount(own.full_buy_rounds)} full-buy round`) &&
                (operator.textContent ?? "").includes(`Verdict on its card: ${held.verdict}.`)
            : own.full_buy_rounds === 0 && (operator.textContent ?? "").includes("No full-buy rounds"),
          `${side}: hold rate`,
        );

        const early = verdicts.find((t) => t.measure === "early_abilities" && t.side === side);
        const enough = early !== undefined && early.verdict !== "Not enough data";
        check((panel(side, "early utility").querySelector("canvas") !== null) === enough, `${side}: comparison only with enough data`);
        if (enough) {
          const all = league[side];
          check(
            (panel(side, "early utility").textContent ?? "").includes(
              `League: ${formatCount(all.early_abilities.total)} in ${formatCount(all.rounds)}.`,
            ),
            `${side}: league totals`,
          );
        }
        if (enough) check(adds(panel(side, "early utility"), own.early_abilities.total), `${side}: compared abilities add up`);
      }
      fireEvent.click(container.querySelectorAll("[name=utility-view]")[1]!);
      for (const side of ["attack", "defence"] as const)
        if (totals) check(adds(panel(side, "early utility"), totals[side].early_abilities.total), `${side}: the team's own squares`);
      check(!/NaN|Infinity/.test(container.textContent ?? ""), "broken value in the team view");
      cleanup();

      const sheet = buildSheet(index, proof, team, map);
      const markdown = toMarkdown(sheet, index.synthetic);
      const page = render(<BriefSheet index={index} proof={proof} team={team} map={map} />).container.textContent ?? "";
      for (const [where, words] of [["brief", page], ["Markdown", markdown]] as const) {
        check(!/NaN|undefined|null|Infinity|Invalid/.test(words.replaceAll(team.name, "")), `broken value in the ${where}`);
        const focus = verdicts.filter((t) => t.verdict === "Prepare" || t.verdict === "Watch");
        check(words.split("Assumes:").length - 1 === focus.reduce((n, t) => n + responsesFor(t).length, 0), `${where}: responses`);
        check(
          (words.match(/Round \d+ at /g) ?? []).length ===
            focus.reduce((n, t) => n + Math.min(roundsOnSheet(focus.length), t.rounds_to_review.length), 0),
          `${where}: rounds to review`,
        );
        for (const t of verdicts) {
          check(words.includes(`${formatCount(t.team_rounds)} ${t.measure === "operator" ? "full-buy round" : "round"}`), `${where}, ${t.side} ${t.measure}: sample size`);
          if (focus.includes(t))
            check(
              words.includes(`Raw gap ${formatGap(t.measure, t.raw_gap!)}, expected next match ${formatGap(t.measure, t.expected_gap!)} (estimate)`),
              `${where}, ${t.side} ${t.measure}: both gaps`,
            );
        }
      }
      check(sheet.items.length + sheet.rest.length === verdicts.length && sheet.timing.length === here.length - verdicts.length, "brief leaves something out");
      cleanup();
    }
  }
  expect(problems.slice(0, 10)).toEqual([]);
  expect(shown).toBe(total);
}
