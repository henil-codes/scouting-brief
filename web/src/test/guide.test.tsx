import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { Guide } from "../components/Guide";
import { Welcome } from "../components/Welcome";
import type { Index, Proof } from "../data/types";
import { readData } from "./files";

const index = readData<Index>("index.json");
const proof = readData<Proof>("proof.json");
const selection = { team: null, map: null, view: "guide" } as const;

beforeEach(() => window.localStorage.clear());

it("takes the numbers about the tool from the proof file", () => {
  const comparison = { prepare_cases: 1234, prepare_repeated: 0.7, any_gap_cases: 1, any_gap_repeated: 1 };
  const text = render(<Guide index={index} proof={{ ...proof, min_rounds: 17, comparison }} selection={selection} />).container.textContent;
  expect(text).toContain("repeated in 70% of 1,234 cases");
  expect(text).toContain("fewer than 17 rounds");
  expect(text).toContain("The numbers on this one are made up.");
});

it("works without a comparison or an example", () => {
  const text = render(<Guide index={{ ...index, example: null }} proof={{ ...proof, comparison: null }} selection={selection} />).container.textContent;
  expect(text).toContain("Likely is not certain.");
  expect(screen.queryByRole("link", { name: /example/ })).toBeNull();
  render(<Welcome example={null} selection={selection} />);
  expect(screen.queryByRole("link", { name: "Show me an example" })).toBeNull();
});

it("still shows and hides the welcome when the browser blocks storage", () => {
  const blocked = () => {
    throw new Error("blocked");
  };
  vi.stubGlobal("localStorage", { getItem: blocked, setItem: blocked });
  render(<Welcome example={index.example} selection={selection} />);
  fireEvent.click(screen.getByRole("button", { name: "Hide this" }));
  expect(screen.queryByRole("region")).toBeNull();
});
