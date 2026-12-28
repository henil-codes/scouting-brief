import type { ContextTendency, Cutoff, JudgedTendency, Tendency, UnjudgedTendency, Verdict } from "../data/types";

export type VerdictTendency = JudgedTendency | UnjudgedTendency;

const ORDER: Record<Verdict, number> = { Prepare: 0, Watch: 1, Ignore: 2, "Not enough data": 3 };

export const hasVerdict = (t: Tendency): t is VerdictTendency => t.verdict !== null;
export const isContext = (t: Tendency): t is ContextTendency => t.verdict === null;

export function cutoffFor(t: Tendency, cutoffs: readonly Cutoff[]): Cutoff | undefined {
  return cutoffs.find((c) => c.measure === t.measure && c.side === t.side);
}

/**
 * Expected gap as a multiple of the smallest gap worth a coach's time. Operator use is a share and
 * abilities are a count, so the plain gaps cannot be compared with each other.
 */
export function strength(t: VerdictTendency, cutoffs: readonly Cutoff[]): number {
  const cutoff = cutoffFor(t, cutoffs);
  return t.expected_gap === null || !cutoff ? 0 : Math.abs(t.expected_gap) / cutoff.noticeable;
}

/** By verdict, then the strongest first. Without a verdict, the largest sample first. */
export function rank(tendencies: readonly Tendency[], cutoffs: readonly Cutoff[]): VerdictTendency[] {
  return tendencies.filter(hasVerdict).sort(
    (a, b) =>
      ORDER[a.verdict] - ORDER[b.verdict] ||
      strength(b, cutoffs) - strength(a, cutoffs) ||
      b.team_rounds - a.team_rounds,
  );
}
