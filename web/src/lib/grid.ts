import type { Cell, CellCounts, LeagueMap } from "../data/types";

/** The squares that are drawn, the same for every grid of one map so they can be compared. */
export interface Frame {
  readonly rows: number;
  readonly columns: number;
  /** Row and column of each square, counted from 1 at the top left. */
  readonly squares: ReadonlyMap<string, Square>;
}

export interface Square {
  readonly row: number;
  readonly column: number;
}

export interface Placed extends Square {
  readonly count: number;
  /** Count divided by all located events, including the few outside the frame. */
  readonly share: number;
}

export interface Compared extends Placed {
  readonly leagueShare: number;
  /** Team share minus league share. */
  readonly gap: number;
}

const key = (c: Pick<Cell, "x" | "y">) => `${c.x},${c.y}`;

/**
 * The largest group of touching squares the league has used on this map. A few recorded positions
 * are far outside the map, and including them would shrink everything else.
 *
 * x points up and y to the right. The game engine's axes are left-handed, so x to the right and y
 * up would show the map mirrored.
 */
export function frameOf(league: LeagueMap): Frame {
  const used = new Map<string, { x: number; y: number; count: number }>();
  for (const side of [league.attack, league.defence])
    for (const c of [...side.operator_kills.cells, ...side.early_abilities.cells])
      used.set(key(c), { x: c.x, y: c.y, count: c.count + (used.get(key(c))?.count ?? 0) });

  let best: Cell[] = [];
  let most = 0;
  const left = new Map(used);
  for (const start of used.values()) {
    if (!left.delete(key(start))) continue;
    const group = [start];
    for (const c of group) // grows while it is read
      for (let x = c.x - 1; x <= c.x + 1; x++)
        for (let y = c.y - 1; y <= c.y + 1; y++) {
          const next = left.get(key({ x, y }));
          if (next && left.delete(key(next))) group.push(next);
        }
    const size = group.reduce((sum, c) => sum + c.count, 0);
    if (size > most) [best, most] = [group, size];
  }

  const top = Math.max(...best.map((c) => c.x));
  const start = Math.min(...best.map((c) => c.y));
  return {
    rows: best.length ? top - Math.min(...best.map((c) => c.x)) + 1 : 0,
    columns: best.length ? Math.max(...best.map((c) => c.y)) - start + 1 : 0,
    squares: new Map(best.map((c) => [key(c), { row: top - c.x + 1, column: c.y - start + 1 }])),
  };
}

const inReadingOrder = (a: Square, b: Square) => a.row - b.row || a.column - b.column;

/** Where the counts go in the frame. Squares without a count are left out. */
export function place(counts: CellCounts, frame: Frame): Placed[] {
  return counts.cells
    .flatMap((c) => {
      const square = frame.squares.get(key(c));
      return square ? [{ ...square, count: c.count, share: c.count / counts.located }] : [];
    })
    .sort(inReadingOrder);
}

/** Every square the league or the team has used, with both shares. */
export function compare(team: CellCounts, league: CellCounts, frame: Frame): Compared[] {
  const counts = new Map(team.cells.map((c) => [key(c), c.count]));
  const leagueCounts = new Map(league.cells.map((c) => [key(c), c.count]));
  return [...frame.squares]
    .filter(([k]) => counts.has(k) || leagueCounts.has(k))
    .map(([k, square]) => {
      const count = counts.get(k) ?? 0;
      const share = team.located ? count / team.located : 0;
      const leagueShare = league.located ? (leagueCounts.get(k) ?? 0) / league.located : 0;
      return { ...square, count, share, leagueShare, gap: share - leagueShare };
    })
    .sort(inReadingOrder);
}

/** Events that are in the total but not on the grid: no reliable position, or far outside the map. */
export function notDrawn(counts: CellCounts, frame: Frame): number {
  return counts.total - place(counts, frame).reduce((sum, c) => sum + c.count, 0);
}
