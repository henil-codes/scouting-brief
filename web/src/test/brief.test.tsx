import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { BriefSheet } from "../components/BriefSheet";
import { ProofPage } from "../components/ProofPage";
import type { Index, JudgedTendency, Proof, TeamFile } from "../data/types";
import { LICENSED } from "../lib/credits";
import { briefFileName, toMarkdown } from "../lib/markdown";
import { RESPONSES, responsesFor } from "../lib/responses";
import { buildSheet, trackRecord } from "../lib/sheet";
import { readData } from "./files";

const index = readData<Index>("index.json");
const proof = readData<Proof>("proof.json");
const team = readData<TeamFile>("teams/s1.json");
const map = "lanternfall";
const judged: JudgedTendency = {
  map, side: "attack", measure: "operator", verdict: "Watch", reason: "uncertain", team_average: 0.5, team_rounds: 50,
  league_average: 0.3, league_rounds: 500, raw_gap: 0.2, expected_gap: 0.15, shared_players: 3.2, evidence_age_days: 10,
  warnings: ["roster has changed"], matching_rounds: 25, rounds_to_review: [],
};

afterEach(() => vi.restoreAllMocks());

describe("responses", () => {
  const lists = Object.entries(RESPONSES).flatMap(([m, sides]) =>
    Object.entries(sides).flatMap(([s, d]) => Object.entries(d).map(([k, options]) => [`${m} ${s} ${k}`, options] as const)),
  );

  it.each(lists)("%s: 2-3 options, each with an assumption and a risk, and no numbers", (_, options) => {
    expect(options.length).toBeGreaterThanOrEqual(2);
    expect(options.length).toBeLessThanOrEqual(3);
    expect(new Set(options.map((o) => o.name)).size).toBe(options.length);
    for (const o of options) {
      for (const text of [o.name, o.action, o.assumes, o.risk]) expect(text.trim()).not.toBe("");
      expect(Object.values(o).join(" ")).not.toMatch(/\d|weakness/i);
    }
  });

  it("follow the measure, the side and the direction", () => {
    expect(responsesFor(judged)).toBe(RESPONSES.operator.attack.more);
    expect(responsesFor({ ...judged, raw_gap: -0.2 })).toBe(RESPONSES.operator.attack.less);
    expect(responsesFor({ ...judged, side: "defence", measure: "early_abilities" })).toBe(RESPONSES.early_abilities.defence.more);
  });

  it("are left out when the habit is not expected to repeat", () => {
    expect(responsesFor({ ...judged, verdict: "Ignore", reason: "expected to fade" })).toEqual([]);
  });
});

describe("Markdown", () => {
  const sheet = buildSheet(index, proof, { ...team, name: "A*B_[x](y) <b>|#" }, map);

  it("does not let a name turn into formatting", () => {
    expect(toMarkdown(sheet, true)).toContain("# Scouting brief: A\\*B\\_\\[x\\](y) \\<b\\>\\|\\# on Lanternfall\n");
  });

  it("says whether the data is made up or licensed", () => {
    expect(toMarkdown(sheet, true)).toContain("**Synthetic data.**");
    expect(toMarkdown(sheet, true)).not.toContain(LICENSED);
    expect(toMarkdown(sheet, false)).toContain(LICENSED);
    expect(toMarkdown(sheet, false)).not.toContain("Synthetic data");
  });

  it("carries the credits, warnings and the caution for Watch", () => {
    const text = toMarkdown(buildSheet(index, proof, { ...team, tendencies: [judged] }, map), true);
    expect(text).toContain("provided by GRID");
    expect(text).toContain("isn't endorsed by Riot Games");
    expect(text).toContain("Roster has changed. On average 3.2 of the latest five players");
    expect(text).toContain("prefer a response that costs little");
  });

  it("names the file after the opponent and map", () => {
    expect(briefFileName({ id: "s1", name: "Zoë's  Owls!" }, "saltworks")).toBe("brief-zoe-s-owls-saltworks.md");
    expect(briefFileName({ id: "77", name: "\u30c1\u30fc\u30e0" }, "saltworks")).toBe("brief-77-saltworks.md");
  });
});

it("quotes the test result of the same measure, side and verdict, next to luck", () => {
  const score = { ...proof.verdicts[0]!, measure: "operator" as const, side: "attack" as const, verdict: "Watch" as const, cases: 1234, repeated: 0.58, by_luck: 0.34 };
  const others = [{ ...score, side: "defence" as const, repeated: 0.9 }, { ...score, verdict: "Ignore" as const, repeated: 0.8 }];
  expect(trackRecord(judged, { ...proof, verdicts: [...others, score] })).toBe(
    "In our test, Watch verdicts of this kind repeated in 58% of 1,234 later cases (by luck: 34%).",
  );
  expect(trackRecord(judged, { ...proof, verdicts: others })).toBeNull();
});

it("shows the licence line and the warnings on the printed page", () => {
  const show = (synthetic: boolean) =>
    render(<BriefSheet index={{ ...index, synthetic }} proof={proof} team={{ ...team, tendencies: [judged] }} map={map} />).container.textContent;
  expect(show(false)).toContain(LICENSED);
  expect(show(true)).not.toContain(LICENSED);
  expect(show(true)).toContain("Roster has changed. On average 3.2");
});

describe("brief buttons", () => {
  const show = () => render(<BriefSheet index={index} proof={proof} team={team} map={map} />);
  const markdown = toMarkdown(buildSheet(index, proof, team, map), true);

  it("print", () => {
    const print = vi.spyOn(window, "print").mockImplementation(() => {});
    show();
    fireEvent.click(screen.getByRole("button", { name: /Print/ }));
    expect(print).toHaveBeenCalledOnce();
  });

  it("copy, and say when the browser refuses", async () => {
    const writeText = vi.fn<(text: string) => Promise<void>>().mockResolvedValueOnce().mockRejectedValueOnce(new Error("no"));
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    show();
    fireEvent.click(screen.getByRole("button", { name: /Copy/ }));
    expect(await screen.findByText("Copied.")).toBeTruthy();
    expect(writeText).toHaveBeenCalledWith(markdown);
    fireEvent.click(screen.getByRole("button", { name: /Copy/ }));
    expect(await screen.findByText(/did not allow copying/)).toBeTruthy();
  });

  it("download", async () => {
    let file: Blob | undefined;
    let name = "";
    URL.createObjectURL = (blob) => ((file = blob as Blob), "blob:x");
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
      name = this.download;
    });
    show();
    fireEvent.click(screen.getByRole("button", { name: /Download/ }));
    expect(name).toBe(briefFileName(team, map));
    const reader = new FileReader(); // jsdom's Blob has no text()
    const text = new Promise((done) => (reader.onload = () => done(reader.result)));
    reader.readAsText(file!);
    expect(await text).toBe(markdown);
  });
});

describe("proof page", () => {
  const show = (over: Partial<Proof> = {}, synthetic = true) =>
    render(<ProofPage index={{ ...index, synthetic }} proof={{ ...proof, ...over }} />).container.textContent ?? "";

  it("shows every verdict, prediction and cut-off", () => {
    show();
    const rows = (heading: string) => screen.getByRole("region", { name: heading }).querySelectorAll("tbody tr:has(td)").length;
    expect(rows("By verdict")).toBe(proof.verdicts.length);
    expect(rows("Raw past average against the blended one")).toBe(proof.predictions.length);
    expect(rows("The rules behind the verdicts")).toBe(proof.cutoffs.length);
  });

  it("puts each number in its own column", () => {
    const score = { ...proof.verdicts[0]!, cases: 1234, repeated: 0.71, likely_range: [0.67, 0.75] as const, by_luck: 0.49, raw_gap: 1.38, expected_gap: 0.96, next_gap: 0.88 };
    show({ verdicts: [score] });
    const cells = [...screen.getByRole("region", { name: "By verdict" }).querySelectorAll("tbody tr:has(td) td")].map((c) => c.textContent);
    expect(cells).toEqual(["1,234", "71% (67\u201375)", "", "49%", "1.38 abilities", "0.96 abilities", "0.88 abilities"]);
  });

  it("says plainly when Prepare missed or met its target", () => {
    const comparison = { prepare_cases: 1000, prepare_repeated: 0.695, any_gap_cases: 3000, any_gap_repeated: 0.647 };
    const missed = show({ comparison, prepare_target: 0.75 });
    expect(missed).toContain("Prepare missed its target.");
    expect(missed).toContain("69.5%");
    expect(missed).toContain("64.7%");
    expect(missed).toContain("1,000 cases");
    expect(show({ comparison, prepare_target: 0.6 })).toContain("Prepare met its target.");
  });

  it("works without a comparison, and shows a reversed gap as negative", () => {
    expect(show({ comparison: null })).toContain("No Prepare verdicts could be scored");
    expect(show({ verdicts: [{ ...proof.verdicts[0]!, next_gap: -0.3 }] })).toContain("\u22120.30 abilities");
  });

  it("says that made-up results prove nothing, and only there", () => {
    expect(show()).toContain("say nothing about the real tool");
    expect(show({}, false)).not.toContain("made-up");
  });
});
