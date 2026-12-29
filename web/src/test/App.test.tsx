import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";
import { App } from "../App";
import type { Index, TeamFile } from "../data/types";
import { readData, serveData } from "./files";

const index = readData<Index>("index.json");
const [first, second] = index.teams.filter((t) => t.maps.length > 1 && reviewable(t.id));
if (!first || !second) throw new Error("The synthetic data needs two teams with several maps and rounds to review");

function reviewable(id: string) {
  return readData<TeamFile>(`teams/${id}.json`).tendencies.find((t) => t.rounds_to_review.length > 0);
}

const byRounds = (maps: Index["maps"]) => [...maps].sort((a, b) => b.rounds - a.rounds).map((m) => m.map);

beforeEach(() => {
  window.history.replaceState(null, "", "/");
  window.localStorage.clear();
  serveData();
});

const chooseTeam = async (name: string) => userEvent.selectOptions(await screen.findByLabelText("Opponent"), name);
const checkedMap = async () => within(await screen.findByRole("group", { name: "Map" })).getByRole("radio", { checked: true }).closest("label")?.textContent?.toLowerCase();

describe("App", () => {
  it("says the data is made up, and asks for an opponent", async () => {
    render(<App />);
    expect(await screen.findByText("Synthetic data.")).toBeTruthy();
    expect(screen.getByText("Choose an opponent to see its tendencies.")).toBeTruthy();
    expect(screen.queryByRole("article")).toBeNull();
  });

  it("welcomes a first-time visitor with a working example", async () => {
    render(<App />);
    await userEvent.click(await screen.findByRole("link", { name: "Show me an example" }));
    expect((await screen.findAllByRole("article")).length).toBe(4);
    expect(window.location.hash).toBe(`#team=${index.example!.team}&map=${index.example!.map}`);
    expect(screen.getByText(/gaps like this repeated little more often than luck/)).toBeTruthy();
    expect(screen.queryByRole("region", { name: "New here?" })).toBeNull();
  });

  it("remembers that the welcome was hidden, and keeps the guide in the menu", async () => {
    const visit = render(<App />);
    await userEvent.click(await screen.findByRole("button", { name: "Hide this" }));
    expect(screen.queryByRole("region", { name: "New here?" })).toBeNull();
    visit.unmount();
    render(<App />);
    await screen.findByLabelText("Opponent");
    expect(screen.queryByRole("region", { name: "New here?" })).toBeNull();
    await userEvent.click(screen.getByRole("link", { name: "How to read this" }));
    expect(await screen.findByRole("heading", { name: "How to read a card" })).toBeTruthy();
  });

  it("opens an opponent on its most played map", async () => {
    render(<App />);
    await chooseTeam(first.name);
    expect((await screen.findAllByRole("article")).length).toBe(4);
    expect(await checkedMap()).toContain(byRounds(first.maps)[0]);
  });

  it("changes the map, keeps it in the address, and goes back", async () => {
    render(<App />);
    await chooseTeam(first.name);
    const other = byRounds(first.maps)[1] ?? "";
    const before = await checkedMap();
    await userEvent.click(await screen.findByRole("radio", { name: new RegExp(other, "i") }));
    await waitFor(async () => expect(await checkedMap()).toContain(other));
    expect(window.location.hash).toBe(`#team=${first.id}&map=${other}`);
    window.history.back();
    await waitFor(async () => expect(await checkedMap()).toBe(before));
  });

  it("opens a shared link", async () => {
    const map = byRounds(second.maps).at(-1) ?? "";
    window.location.hash = `#team=${second.id}&map=${map}`;
    render(<App />);
    expect((await screen.findByRole("heading", { level: 2, name: new RegExp(`^${second.name} on ${map}$`, "i") }))).toBeTruthy();
  });

  it("lists the rounds to review with the count they were picked from", async () => {
    window.location.hash = `#team=${first.id}&map=${reviewable(first.id)?.map}`;
    render(<App />);
    const summary = (await screen.findAllByText(/rounds to review$/))[0]!;
    const details = summary.closest("details")!;
    expect(details.open).toBe(false);
    await userEvent.click(summary);
    expect(details.open).toBe(true);
    expect(within(details).getAllByRole("listitem").length).toBe(8);
    expect(details.textContent).toMatch(/in \d+ of \d+ (full-buy )?rounds\. These are examples picked because they fit/);
  });

  it("moves between the views and keeps the opponent", async () => {
    window.location.hash = `#team=${first.id}`;
    render(<App />);
    await userEvent.click(await screen.findByRole("link", { name: "One-page brief" }));
    expect(await screen.findByRole("button", { name: "Print or save as PDF" })).toBeTruthy();
    expect(screen.queryByRole("article")).toBeNull();
    await userEvent.click(screen.getByRole("link", { name: "Can you trust it?" }));
    expect(await screen.findByRole("heading", { name: "How often the verdicts held up" })).toBeTruthy();
    expect(screen.queryByLabelText("Opponent")).toBeNull();
    await userEvent.click(screen.getByRole("link", { name: "Tendencies" }));
    expect((await screen.findAllByRole("article")).length).toBe(4);
  });

  it("stays on the brief when the opponent changes", async () => {
    window.location.hash = `#team=${first.id}&view=brief`;
    render(<App />);
    await screen.findByRole("button", { name: "Copy Markdown" });
    await chooseTeam(second.name);
    expect(await screen.findByRole("heading", { level: 2, name: new RegExp(`^${second.name} on `) })).toBeTruthy();
    expect(window.location.hash).toContain("view=brief");
  });

  it("explains an unknown opponent, a missing team file and missing data", async () => {
    window.location.hash = "#team=nobody";
    const unknown = render(<App />);
    expect(await screen.findByText(/not in this data/)).toBeTruthy();
    unknown.unmount();

    window.location.hash = `#team=${first.id}`;
    serveData([`teams/${first.id}.json`]);
    const broken = render(<App />);
    expect((await screen.findByRole("alert")).textContent).toContain("opponent's file");
    broken.unmount();

    serveData([`maps/${byRounds(first.maps)[0]}.json`]);
    const noMap = render(<App />);
    expect((await screen.findByRole("alert")).textContent).toContain("no map views");
    expect(screen.getAllByRole("article").length).toBe(4);
    noMap.unmount();

    serveData(["index.json"]);
    render(<App />);
    expect((await screen.findByRole("alert")).textContent).toContain("python -m pipeline.export");
  });
});
