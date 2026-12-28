import { readdirSync } from "node:fs";
import { expect, it } from "vitest";
import type { Index } from "../data/types";
import { teamLabels } from "../lib/format";
import { checkPart, PARTS } from "./everyFile";
import { readData } from "./files";

it("gives every opponent its own name in the picker", () => {
  const { teams } = readData<Index>("index.json");
  expect(new Set(teamLabels(teams).values()).size).toBe(teams.length);
});

it("has a test file for every part", () => {
  expect(readdirSync("src/test").filter((f) => /^everyFile\.\d+\.test\.tsx$/.test(f)).length).toBe(PARTS);
});

checkPart(0);
