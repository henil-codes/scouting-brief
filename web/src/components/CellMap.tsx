import { useEffect, useRef, useState } from "react";
import type { PointerEvent } from "react";
import type { Frame, Square } from "../lib/grid";

const CELL = 48;
const EDGE = 22; // room for the row and column numbers
const STRONGEST = 0.6; // so the number on a square stays readable

export interface MapSquare extends Square {
  /** Written on the square. Empty for squares not worth a number. */
  readonly label: string;
  /** From -1 (less) through 0 (plain) to 1 (more). */
  readonly tint: number;
  readonly detail: string;
}

interface Props {
  /** Says what the grid shows, for screen readers. */
  readonly name: string;
  readonly frame: Frame;
  readonly squares: readonly MapSquare[];
}

/** A plain grid seen from above, drawn from grouped positions only. */
export function CellMap({ name, frame, squares }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [active, setActive] = useState<Square | null>(null);
  const width = EDGE + frame.columns * CELL;
  const height = EDGE + frame.rows * CELL;

  useEffect(() => {
    const draw = () => canvas.current && paint(canvas.current, frame, squares, width, height);
    draw();
    const theme = window.matchMedia("(prefers-color-scheme: dark)");
    theme.addEventListener("change", draw);
    return () => theme.removeEventListener("change", draw);
  }, [frame, squares, width, height]);

  const point = (e: PointerEvent<HTMLCanvasElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const scale = width / box.width;
    setActive({
      column: Math.floor(((e.clientX - box.left) * scale - EDGE) / CELL) + 1,
      row: Math.floor(((e.clientY - box.top) * scale - EDGE) / CELL) + 1,
    });
  };
  const shown = active && squares.find((s) => s.row === active.row && s.column === active.column);
  const right = shown && shown.column > frame.columns / 2;
  const middle = shown ? ((EDGE + (shown.column - 0.5) * CELL) / width) * 100 : 0;

  return (
    <div className="relative" style={{ maxWidth: width }}>
      <canvas
        ref={canvas}
        role="img"
        aria-label={name}
        className="block h-auto w-full"
        style={{ aspectRatio: `${width} / ${height}` }}
        onPointerMove={point}
        onPointerDown={point}
        onPointerLeave={(e) => e.pointerType === "mouse" && setActive(null)}
      />
      {shown && (
        <p
          className="pointer-events-none absolute z-10 w-max max-w-52 rounded-md border border-line bg-surface px-2 py-1 text-xs shadow-md"
          style={{
            top: `${((EDGE + shown.row * CELL) / height) * 100}%`,
            ...(right ? { right: `${100 - middle}%` } : { left: `${middle}%` }),
          }}
        >
          <span className="block font-semibold">
            Row {shown.row}, column {shown.column}
          </span>
          {shown.detail}
        </p>
      )}
    </div>
  );
}

function paint(canvas: HTMLCanvasElement, frame: Frame, squares: readonly MapSquare[], width: number, height: number) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const sharp = Math.max(2, window.devicePixelRatio);
  canvas.width = width * sharp; // also clears it
  canvas.height = height * sharp;
  ctx.scale(sharp, sharp);
  const style = getComputedStyle(canvas);
  const colour = (name: string) => style.getPropertyValue(name).trim();
  const box = (s: Square) => [EDGE + (s.column - 1) * CELL + 1, EDGE + (s.row - 1) * CELL + 1, CELL - 2, CELL - 2] as const;

  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.font = `12px ${style.fontFamily}`;
  ctx.fillStyle = colour("--muted");
  for (let c = 1; c <= frame.columns; c++) ctx.fillText(String(c), EDGE + (c - 0.5) * CELL, EDGE / 2);
  for (let r = 1; r <= frame.rows; r++) ctx.fillText(String(r), EDGE / 2, EDGE + (r - 0.5) * CELL);

  ctx.fillStyle = colour("--cell");
  for (const s of frame.squares.values()) ctx.fillRect(...box(s));

  ctx.font = `600 14px ${style.fontFamily}`;
  for (const s of squares) {
    ctx.globalAlpha = Math.min(1, Math.abs(s.tint)) * STRONGEST;
    ctx.fillStyle = colour(s.tint < 0 ? "--less" : "--more");
    ctx.fillRect(...box(s));
    ctx.globalAlpha = 1;
    ctx.fillStyle = colour("--ink");
    ctx.fillText(s.label, EDGE + (s.column - 0.5) * CELL, EDGE + (s.row - 0.5) * CELL);
  }
}

interface TableProps {
  readonly caption: string;
  readonly columns: readonly string[];
  readonly rows: readonly (Square & { readonly values: readonly string[] })[];
}

/** The same numbers as text, for keyboards, screen readers and touch. */
export function SquareTable({ caption, columns, rows }: TableProps) {
  return (
    <details className="mt-2 text-sm">
      <summary className="cursor-pointer font-semibold">Squares as a table</summary>
      <table className="mt-2 w-full text-left tabular-nums">
        <caption className="sr-only">{caption}</caption>
        <thead className="text-muted">
          <tr className="border-b border-line *:py-1 *:pr-2 *:font-normal">
            <th scope="col">Square</th>
            {columns.map((c) => (
              <th key={c} scope="col">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={`${r.row}-${r.column}`} className="border-b border-line last:border-0 *:py-1 *:pr-2">
              <th scope="row" className="font-normal">
                Row {r.row}, column {r.column}
              </th>
              {r.values.map((v, i) => (
                <td key={columns[i]}>{v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}
