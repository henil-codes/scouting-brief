import type { Index, JudgedTendency, Proof } from "../data/types";
import { formatPercent, plural } from "../lib/format";
import { type Selection, selectionHash } from "../lib/selection";
import { TendencyCard } from "./TendencyCard";

/** Invented for this page, in the shape of a real card. The page says so. */
const EXAMPLE: JudgedTendency = {
  map: "example", side: "defence", measure: "operator", verdict: "Ignore", reason: "expected to fade",
  team_average: 0.2, team_rounds: 30, league_average: 0.38, league_rounds: 1000, raw_gap: -0.18, expected_gap: -0.108,
  shared_players: 5, evidence_age_days: 30, warnings: [], matching_rounds: null, rounds_to_review: [],
};

interface Props {
  readonly index: Index;
  readonly proof: Proof;
  readonly selection: Selection;
}

export function Guide({ index, proof, selection }: Props) {
  const c = proof.comparison;
  return (
    <div className="mt-8 space-y-10">
      <section aria-labelledby="guide-card">
        <h2 id="guide-card" className="text-xl font-semibold">
          How to read a card
        </h2>
        <p className="mt-1 text-sm text-muted">Each card is one habit of the opponent. The numbers on this one are made up.</p>
        <div className="mt-3">
          <TendencyCard tendency={EXAMPLE} record={null} cutoff={undefined} minRounds={proof.min_rounds} scale={0.2} />
        </div>
        <Terms
          terms={[
            ["The title", "is what the opponent does, on attack or on defence, compared with the average of the league."],
            ["The rounds", "are how much evidence there is. A gap over 30 rounds is much less certain than the same gap over 150."],
            ["Raw gap", "is what we saw: the distance from the league average in past rounds. Here, 18 points less often."],
            [
              "Expected next match",
              "is what we think will be left of it. We pull small samples towards the league average, because large gaps over few rounds tend to shrink. Here, 18 points becomes 11.",
            ],
            ["The verdict", "says whether gaps like this lasted in our test. This one did not last often enough, so it is not worth your time."],
          ]}
        />
        <p className="mt-3 text-sm">
          Real cards also say how often verdicts of that kind repeated, next to what luck alone would give. If the two
          numbers are close, the verdict tells you little.
        </p>
        {index.example !== null && (
          <p className="mt-3 text-sm">
            <a href={selectionHash({ ...index.example, view: "cards" })} className="font-semibold underline">
              Open an example opponent
            </a>
          </p>
        )}
      </section>

      <section aria-labelledby="guide-verdicts">
        <h2 id="guide-verdicts" className="text-xl font-semibold">
          The four verdicts
        </h2>
        <Terms
          terms={[
            [
              "Prepare",
              `is likely to repeat, so plan for it. Likely is not certain${c ? `: in our test it repeated in ${formatPercent(c.prepare_repeated)} of ${plural(c.prepare_cases, "case")}` : ""}.`,
            ],
            ["Watch", "is a real-looking gap that may or may not repeat. Choose an answer that costs little."],
            ["Ignore", "is close to the average, or a gap that we expect to fade."],
            ["Not enough data", `means we cannot say. There are fewer than ${plural(proof.min_rounds, "round")} of the team, or too few of the league. It does not mean the habit is not there.`],
          ]}
        />
      </section>

      <section aria-labelledby="guide-words">
        <h2 id="guide-words" className="text-xl font-semibold">
          Words we use
        </h2>
        <Terms
          terms={[
            ["Tendency", "is a habit that shows up more or less often than for other teams. It is not the same as a weakness."],
            ["pts", "are percentage points. From 38% to 20% is 18 points."],
            ["Full buy", "is a round in which the team's loadout is worth 18,000 or more."],
            ["Early abilities", "are the abilities a team uses in the first 20 seconds of a round."],
          ]}
        />
        <p className="mt-3 text-sm">
          Want the evidence?{" "}
          <a href={selectionHash({ ...selection, view: "proof" })} className="underline">
            See how often the verdicts held up
          </a>
          .
        </p>
      </section>
    </div>
  );
}

function Terms({ terms }: { readonly terms: readonly (readonly [term: string, meaning: string])[] }) {
  return (
    <dl className="mt-3 space-y-2 text-sm">
      {terms.map(([term, meaning]) => (
        <div key={term} className="sm:grid sm:grid-cols-[11rem_1fr] sm:gap-x-4">
          <dt className="font-semibold">{term}</dt>
          <dd>{meaning}</dd>
        </div>
      ))}
    </dl>
  );
}
