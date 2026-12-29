import type { ReactNode } from "react";
import type { Index, MeasureId, Proof, Side, VerdictScore } from "../data/types";
import { formatCount, formatGap, formatPercent, formatSize, measureLabel, plural, SIDE } from "../lib/format";

interface Props {
  readonly index: Index;
  readonly proof: Proof;
}

/** The hold-out test. Every number comes from proof.json, including the ones that look bad. */
export function ProofPage({ index, proof }: Props) {
  const name = (side: Side, measure: MeasureId) => `${SIDE[side]}: ${measureLabel(index.measures, measure)}`;
  const groups = proof.cutoffs.map((c) => ({
    cutoff: c,
    name: name(c.side, c.measure),
    scores: proof.verdicts.filter((v) => v.measure === c.measure && v.side === c.side),
  }));
  return (
    <div className="mt-8 space-y-10">
      <section aria-labelledby="proof">
        <h2 id="proof" className="text-xl font-semibold">
          How often the verdicts held up
        </h2>
        <p className="mt-1 text-sm">
          We chose every rule on the earlier {formatCount(proof.earlier_matches)} matches, then scored it once on the later{" "}
          {formatCount(proof.later_matches)}. Each verdict used only matches played before the one it was scored on.
        </p>
        {index.synthetic && (
          <p className="mt-2 text-sm text-muted">
            These results come from made-up matches, so they say nothing about the real tool. The results on real matches
            are in <code>docs/FINDINGS.md</code>.
          </p>
        )}
        <Headline proof={proof} />
      </section>

      <Block id="by-verdict" title="By verdict">
        <p className="mt-1 text-sm text-muted">
          "Repeated" means the team was on the same side of the league average again in its next match. "By luck" is how
          often any team lands on that side, which is not always half. The gaps are average sizes: what the past rounds
          showed, what we expected, and what came next.
        </p>
        <p className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
          <span className="flex items-center gap-1.5">
            <span aria-hidden="true" className="size-2.5 rounded-full bg-accent" /> Repeated
          </span>
          <span className="flex items-center gap-1.5">
            <span aria-hidden="true" className="h-0.5 w-5 bg-accent" /> Likely range (95%)
          </span>
          <span className="flex items-center gap-1.5">
            <span aria-hidden="true" className="h-3.5 w-0.5 bg-ink" /> By luck
          </span>
          <span>The scale runs from 0% to 100%.</span>
        </p>
        <Table head={["Verdict", "Cases", "Repeated", "", "By luck", "Raw gap", "Expected", "Next match"]}>
          {groups.map((g) => (
            <tbody key={g.name}>
              <tr>
                <th scope="rowgroup" colSpan={8} className="px-3 pt-4 pb-1 font-semibold">
                  {g.name}
                </th>
              </tr>
              {g.scores.map((v) => (
                <tr key={v.verdict} className="border-b border-line *:px-3 *:py-2">
                  <th scope="row" className="font-normal">
                    {v.verdict}
                  </th>
                  <td>{formatCount(v.cases)}</td>
                  <td className="whitespace-nowrap">
                    <strong>{formatPercent(v.repeated)}</strong>{" "}
                    <span className="text-muted">
                      ({(v.likely_range[0] * 100).toFixed(0)}&ndash;{(v.likely_range[1] * 100).toFixed(0)})
                    </span>
                  </td>
                  <td>
                    <Track score={v} />
                  </td>
                  <td>{formatPercent(v.by_luck)}</td>
                  <td className="whitespace-nowrap">{formatSize(v.measure, v.raw_gap)}</td>
                  <td className="whitespace-nowrap">
                    {v.expected_gap === null ? "\u2013" : formatSize(v.measure, v.expected_gap)}
                  </td>
                  <td className="whitespace-nowrap">{formatGap(v.measure, v.next_gap).replace("+", "")}</td>
                </tr>
              ))}
            </tbody>
          ))}
        </Table>
      </Block>

      <Block id="predictions" title="Raw past average against the blended one">
        <p className="mt-1 text-sm text-muted">
          How much smaller the prediction error was than when guessing the league average for every team. Above 0 is
          better, below 0 is worse. "Blended" mixes a team's record with the league average, so small samples count less.
          Timing gets no verdict: it was not picked for verdicts because it helped too little in the research.
        </p>
        <Table head={["Measure", "Raw past average", "Blended", "Rounds scored"]}>
          <tbody>
            {proof.predictions.map((p) => (
              <tr key={`${p.side}-${p.measure}`} className="border-b border-line last:border-0 *:px-3 *:py-2">
                <th scope="row" className="font-normal">
                  {name(p.side, p.measure)}
                </th>
                <td>{signed(p.raw)}</td>
                <td>{signed(p.blended)}</td>
                <td>{formatCount(p.rounds)}</td>
              </tr>
            ))}
          </tbody>
        </Table>
      </Block>

      <Block id="rules" title="The rules behind the verdicts">
        <p className="mt-1 text-sm text-muted">
          Under {plural(proof.min_rounds, "team round")} the verdict is "Not enough data". "Noticeable" is our own
          judgement of what is worth a coach's time. The other cut-offs were chosen on the earlier matches. "League rounds
          mixed in" is how many rounds at the league average are added to a team's record.
        </p>
        <Table head={["Measure", "Noticeable raw gap", "Prepare, expected gap from", "Ignore, expected gap under", "League rounds mixed in"]}>
          <tbody>
            {groups.map(({ cutoff: c, name }) => (
              <tr key={name} className="border-b border-line last:border-0 *:px-3 *:py-2">
                <th scope="row" className="font-normal">
                  {name}
                </th>
                <td>{formatSize(c.measure, c.noticeable)}</td>
                <td>{c.prepare === null ? "Never: Watch at most" : formatSize(c.measure, c.prepare)}</td>
                <td>{c.ignore === 0 ? "No extra cut-off" : formatSize(c.measure, c.ignore)}</td>
                <td>{c.k}</td>
              </tr>
            ))}
          </tbody>
        </Table>
        <p className="mt-2 text-xs text-muted">A raw gap that is not noticeable is always Ignore.</p>
      </Block>

      <Block id="limits" title="Limits">
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
          <li>A verdict is about the habit repeating. It does not say that preparing for it wins rounds.</li>
          <li>The ways to respond are general ideas and were not part of this test.</li>
          <li>Some of the repetition may come from map choice, region and opponents, not from the team itself.</li>
          {!index.synthetic && (
            <>
              <li>Most of the matches are from Game Changers.</li>
              <li>
                Operator use and early abilities were picked after research that had already seen the later matches, so
                these results may be slightly flattering.
              </li>
            </>
          )}
          <li>The later matches have now been used. A changed rule needs new matches for a fair test.</li>
        </ul>
      </Block>
    </div>
  );
}

const signed = (percent: number) => {
  const size = Math.abs(percent).toFixed(1);
  return `${Number(size) === 0 ? "" : percent > 0 ? "+" : "\u2212"}${size}%`;
};

function Headline({ proof }: { readonly proof: Proof }) {
  const c = proof.comparison;
  if (!c) return <p className="mt-4 text-sm">No Prepare verdicts could be scored on the later matches.</p>;
  const missed = c.prepare_repeated < proof.prepare_target;
  return (
    <>
      <dl className="mt-4 grid gap-4 sm:grid-cols-2">
        <Stat label="Prepare verdicts that repeated" value={c.prepare_repeated} cases={c.prepare_cases} />
        <Stat label="Every noticeable raw gap, if you believed them all" value={c.any_gap_repeated} cases={c.any_gap_cases} />
      </dl>
      <p className="mt-3 text-sm">
        <strong>{missed ? "Prepare missed its target." : "Prepare met its target."}</strong> It was meant to repeat at
        least {formatPercent(proof.prepare_target)} of the time.
        {missed && " We report that and left the rule as it was, because changing it afterwards would make the test meaningless."}
      </p>
    </>
  );
}

function Stat({ label, value, cases }: { readonly label: string; readonly value: number; readonly cases: number }) {
  return (
    <div className="flex flex-col rounded-lg border border-line bg-surface p-4">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="text-3xl font-semibold">{formatPercent(value, 1)}</dd>
      <dd className="text-sm text-muted">of {plural(cases, "case")}</dd>
    </div>
  );
}

/** The numbers stand beside it in the table, so screen readers can skip it. */
function Track({ score: v }: { readonly score: VerdictScore }) {
  const [low, high] = v.likely_range;
  return (
    <div aria-hidden="true" className="relative h-5 w-36">
      <span className="absolute inset-x-0 top-1/2 h-px bg-line" />
      <span
        className="absolute top-1/2 h-0.5 -translate-y-1/2 bg-accent"
        style={{ left: `${low * 100}%`, width: `${(high - low) * 100}%` }}
      />
      <span className="absolute inset-y-0.5 w-0.5 -translate-x-1/2 bg-ink" style={{ left: `${v.by_luck * 100}%` }} />
      <span
        className="absolute top-1/2 size-2.5 -translate-1/2 rounded-full bg-accent ring-2 ring-surface"
        style={{ left: `${v.repeated * 100}%` }}
      />
    </div>
  );
}

function Block({ id, title, children }: { readonly id: string; readonly title: string; readonly children: ReactNode }) {
  return (
    <section aria-labelledby={id}>
      <h2 id={id} className="text-xl font-semibold">
        {title}
      </h2>
      {children}
    </section>
  );
}

function Table({ head, children }: { readonly head: readonly string[]; readonly children: ReactNode }) {
  return (
    <div className="mt-3 overflow-x-auto rounded-lg border border-line bg-surface">
      <table className="w-full text-left text-sm tabular-nums">
        <thead className="text-muted">
          <tr className="border-b border-line *:px-3 *:py-2 *:font-normal">
            {head.map((h, i) =>
              h === "" ? <td key={i} /> : (
                <th key={i} scope="col">
                  {h}
                </th>
              ),
            )}
          </tr>
        </thead>
        {children}
      </table>
    </div>
  );
}
