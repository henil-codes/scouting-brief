import { GRID_CREDIT, LICENSED, RIOT_NOTICE } from "./credits";
import { RESPONSES_NOTE } from "./responses";
import type { Sheet } from "./sheet";

/** Team and event names can hold any character, so nothing in them may turn into formatting. */
const plain = (text: string) => text.replace(/\s+/g, " ").replace(/[\\`*_[\]<>#|~&]/g, "\\$&");

const list = (lines: readonly string[]) => lines.map((l) => `- ${plain(l)}`).join("\n");

export function toMarkdown(sheet: Sheet, synthetic: boolean): string {
  const blocks = [
    `# Scouting brief: ${plain(sheet.title)}`,
    synthetic ? "**Synthetic data.** Every team, map, event and number here is made up." : `**${LICENSED}**`,
    `${sheet.summary} ${sheet.dates}`,
  ];
  for (const item of sheet.items) {
    blocks.push(`## ${item.verdict}: ${plain(item.title)}`, list([...item.facts, ...item.warnings]));
    blocks.push(`**Ways to respond.** ${RESPONSES_NOTE}${item.responsesNote === null ? "" : ` ${item.responsesNote}`}`);
    blocks.push(
      item.responses
        .map((r, i) => `${i + 1}. **${r.name}.** ${r.action}\n   - Assumes: ${r.assumes}\n   - Risk: ${r.risk}`)
        .join("\n"),
    );
    if (item.roundsNote !== null) blocks.push(`**Rounds to review.** ${plain(item.roundsNote)}`, list(item.rounds));
  }
  if (sheet.rest.length > 0) blocks.push("## No preparation suggested", list(sheet.rest));
  if (sheet.timing.length > 0) blocks.push("## Timing, for context only", list(sheet.timing));
  blocks.push("---", GRID_CREDIT, RIOT_NOTICE);
  return `${blocks.join("\n\n")}\n`;
}

/** Such as "brief-copper-umbrellas-saltworks.md". Falls back to the id for names without plain letters. */
export function briefFileName(team: { readonly id: string; readonly name: string }, map: string): string {
  const slug = (text: string) => text.normalize("NFKD").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  return `brief-${slug(team.name) || slug(team.id)}-${slug(map)}.md`;
}
