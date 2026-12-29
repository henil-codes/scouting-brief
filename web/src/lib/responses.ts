import type { Side, VerdictMeasure } from "../data/types";
import type { VerdictTendency } from "./rank";

/** One way to answer a tendency. General game advice: nothing here is measured or tested on the data. */
export interface ResponseOption {
  readonly name: string;
  readonly action: string;
  /** What must be true for this to work. */
  readonly assumes: string;
  readonly risk: string;
}

type Direction = "more" | "less";

/**
 * By the opponent's side, so "attack" options are for when we defend. Keep 2-3 per list: a coach
 * should choose, not be told. No numbers here, because they would not come from the pipeline.
 */
export const RESPONSES: Record<VerdictMeasure, Record<Side, Record<Direction, readonly ResponseOption[]>>> = {
  operator: {
    attack: {
      more: [
        {
          name: "Give up the long lines early",
          action: "Start in close or off-angle positions the Operator cannot see from range, and change position after first contact.",
          assumes: "Their Operator looks for an opening kill on a long line.",
          risk: "They take that space for free, and you learn less about where they are going.",
        },
        {
          name: "Contest the line as a pair",
          action: "Smoke or flash the Operator's usual line, then take a close fight with a second player ready to trade.",
          assumes: "The rounds to review show the Operator on the same line again and again.",
          risk: "It spends utility the site may need later, and a failed fight can cost two players.",
        },
        {
          name: "Keep utility to deny their re-peek",
          action: "Hold the site with crossfires and keep a smoke or flash for the moment the Operator player moves up.",
          assumes: "The Operator has to move forward with the team to help on the site.",
          risk: "If the Operator stays back and holds the flank or the post-plant, the saved utility does little.",
        },
      ],
      less: [
        {
          name: "Hold longer lines",
          action: "Let a rifle or your own Operator watch a long line at the start of the round, with an escape route.",
          assumes: "They seldom have an Operator to win that long-range fight.",
          risk: "Less often is not never. A flash or a fast group can still overrun a player who is far forward.",
        },
        {
          name: "Push for early information",
          action: "Send two players to take space early on one side of the map, then fall back once they have seen something.",
          assumes: "There is no Operator covering the lines you cross.",
          risk: "If the push fails, the site behind it is short of players.",
        },
      ],
    },
    defence: {
      more: [
        {
          name: "Clear the line with utility first",
          action: "Smoke or flash the Operator's usual line before anyone crosses it, and cross together.",
          assumes: "The Operator holds a few regular spots. Check the kill squares and the rounds to review.",
          risk: "It leaves less utility for the site, and the Operator may have moved.",
        },
        {
          name: "Play away from the Operator",
          action: "Start with a slow, spread-out setup, find the Operator, then attack the other part of the map.",
          assumes: "One Operator covers one area, and you can find it without losing a player.",
          risk: "It takes time, and the Operator can rotate or pick off a player who is alone.",
        },
        {
          name: "Rush in close together",
          action: "Move in fast as a group behind flashes, so the next player can trade after the first shot.",
          assumes: "The Operator player has little close support and cannot fall back in time.",
          risk: "A late flash or a well-placed crossfire can lose the round in seconds.",
        },
      ],
      less: [
        {
          name: "Take long lines early",
          action: "Use rifles to win space on the long lines at the start of the round, with a second player ready to trade.",
          assumes: "Few of those lines are held by an Operator.",
          risk: "Less often is not never, so the first player across should still expect one.",
        },
        {
          name: "Bring your own Operator",
          action: "On a full buy, use an Operator to look for the opening kill before you commit to a site.",
          assumes: "They seldom have an Operator to answer it, and you have a player who is comfortable with it.",
          risk: "It is expensive, slows the attack, and is weaker once you have to enter a site.",
        },
        {
          name: "Save the utility for the site",
          action: "Skip some of the smokes and flashes you would use against an Operator, and use them on the site instead.",
          assumes: "Early information shows no Operator this round.",
          risk: "If one is there after all, you cross its line without cover.",
        },
      ],
    },
  },
  early_abilities: {
    attack: {
      more: [
        {
          name: "Fall back, then retake the space",
          action: "Leave the contested area when the early utility lands, and return with a partner when it runs out.",
          assumes: "The early utility is for map control, not for an immediate site hit.",
          risk: "If they run in right behind it, they reach the site against few defenders.",
        },
        {
          name: "Save your own utility for later",
          action: "Answer with as little as possible early, and keep smokes and stalling abilities for the late site hit.",
          assumes: "They have noticeably less left at the end of the round.",
          risk: "Some abilities recharge, and players can die with their utility unused.",
        },
        {
          name: "Counter-push after it is used",
          action: "Once the early utility ends, take a quick fight as a pair, with a flash or information ability of your own.",
          assumes: "There is a gap between their early utility and their next move.",
          risk: "You leave a strong position, and losing the fight opens the map for them.",
        },
      ],
      less: [
        {
          name: "Stay patient for the late hit",
          action: "Keep stalling utility on the sites and do not rotate on small signs of pressure.",
          assumes: "They save their utility for a late site hit.",
          risk: "They can take map control cheaply, and a patient setup rotates late.",
        },
        {
          name: "Take space early",
          action: "Use an information ability or flash to win ground in the first seconds, then hold it or fall back.",
          assumes: "They have little early utility planned to stop you.",
          risk: "They may be waiting with crosshairs ready for exactly that push.",
        },
      ],
    },
    defence: {
      more: [
        {
          name: "Draw it out, then wait",
          action: "Show pressure to make them use utility, step back, and attack after it runs out.",
          assumes: "They react to early pressure, and what they used does not come back soon.",
          risk: "It uses up your clock and some of your own utility.",
        },
        {
          name: "Start where they use less",
          action: "Use the early utility map and the rounds to review to choose a calmer area for your first moves.",
          assumes: "They use it from the same places next match.",
          risk: "The map shows where players stood, not where the abilities landed, and setups change.",
        },
        {
          name: "Regroup for a late hit",
          action: "Keep everyone alive through the first part of the round, then attack one site together with full utility.",
          assumes: "They have less left to slow a late attack or support a retake.",
          risk: "Little time is left if the first attempt is stopped, and they may have kept key abilities.",
        },
      ],
      less: [
        {
          name: "Take map control cheaply",
          action: "Win early space with few abilities of your own, and keep the rest for the site.",
          assumes: "They give up early space more than they fight for it.",
          risk: "They still have their utility for when you attack the site.",
        },
        {
          name: "Fake before you commit",
          action: "Show a convincing attack on one site to draw out utility, then decide where to go.",
          assumes: "They are saving utility for the site hit and will react to a fake.",
          risk: "If they do not react, you have spent time and utility for nothing.",
        },
      ],
    },
  },
};

/** Only for habits that may repeat. Answering one we expect to fade would waste preparation. */
export function responsesFor(t: VerdictTendency): readonly ResponseOption[] {
  if (t.verdict !== "Prepare" && t.verdict !== "Watch") return [];
  return RESPONSES[t.measure][t.side][t.raw_gap > 0 ? "more" : "less"];
}

export const RESPONSES_NOTE = "General ideas to choose from, not tested on the data.";
export const WATCH_NOTE = "This one is uncertain, so prefer a response that costs little if the tendency does not show up.";
