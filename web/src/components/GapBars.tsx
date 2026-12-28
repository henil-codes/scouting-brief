import type { JudgedTendency } from "../data/types";
import { formatGap } from "../lib/format";

interface Props {
  readonly tendency: JudgedTendency;
  /** Largest gap the scale must fit. The same for every card of one measure, so cards compare. */
  readonly scale: number;
}

/** The raw gap over the smaller gap to expect, both from the league average in the middle. */
export function GapBars({ tendency: t, scale }: Props) {
  return (
    <div>
      <dl className="space-y-1.5">
        <Row label="Raw gap, past rounds" value={formatGap(t.measure, t.raw_gap)} gap={t.raw_gap} scale={scale} fill="bg-raw" />
        <Row
          label="Expected next match (estimate)"
          value={formatGap(t.measure, t.expected_gap)}
          gap={t.expected_gap}
          scale={scale}
          fill="bg-accent"
        />
      </dl>
      <p aria-hidden="true" className="mt-1 hidden text-center text-xs text-muted sm:ml-[21rem] sm:block">
        less &larr; league average &rarr; more
      </p>
    </div>
  );
}

interface RowProps {
  readonly label: string;
  readonly value: string;
  readonly gap: number;
  readonly scale: number;
  readonly fill: string;
}

function Row({ label, value, gap, scale, fill }: RowProps) {
  const width = scale > 0 ? Math.min(50, (Math.abs(gap) / scale) * 50) : 0;
  return (
    <div className="grid grid-cols-[1fr_auto] items-center gap-x-3 gap-y-1 sm:grid-cols-[13.5rem_6rem_1fr]">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="text-right text-sm font-semibold tabular-nums">{value}</dd>
      <dd aria-hidden="true" className="relative col-span-2 h-4 sm:col-span-1">
        <span className="absolute inset-y-0 left-1/2 w-px bg-muted" />
        <span
          className={`absolute inset-y-0.5 ${fill} ${gap >= 0 ? "left-1/2 rounded-r" : "right-1/2 rounded-l"}`}
          style={{ width: `${width}%` }}
        />
      </dd>
    </div>
  );
}
