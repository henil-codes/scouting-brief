import type { ReactNode } from "react";
import { Brief } from "./components/Brief";
import { BriefSheet } from "./components/BriefSheet";
import { Guide } from "./components/Guide";
import { MapPicker, TeamPicker } from "./components/Pickers";
import { ProofPage } from "./components/ProofPage";
import { Welcome } from "./components/Welcome";
import type { Index, LeagueMap, Proof, TeamFile } from "./data/types";
import { useJson } from "./data/useJson";
import { GRID_CREDIT, RIOT_NOTICE } from "./lib/credits";
import { select, type Selection, selectionHash, useSelection, type View } from "./lib/selection";

export function App() {
  const index = useJson<Index>("index.json");
  const proof = useJson<Proof>("proof.json");
  const selection = useSelection();
  return (
    <div className="mx-auto max-w-4xl px-4 py-6 sm:py-10 print:max-w-none print:p-0">
      {index.status === "ready" && index.data.synthetic && (
        <p role="note" className="mb-6 rounded-md border border-dashed border-muted px-3 py-2 text-sm print:mb-2 print:py-0.5 print:text-[8pt]">
          <strong>Synthetic data.</strong> Every team, map, event and number here is made up.
        </p>
      )}
      <header className={selection.view === "brief" ? "print:hidden" : undefined}>
        <h1 className="text-2xl font-bold">Scouting brief</h1>
        <p className="mt-1 text-muted">
          Which opponent tendencies are likely to repeat next match, and which are not. For professional teams and their
          coaches.
        </p>
        <Navigation selection={selection} />
      </header>
      <main>
        {index.status === "failed" || proof.status === "failed" ? (
          <Message alert>
            The data files could not be loaded. Create them with <code>python -m pipeline.export</code>, or run{" "}
            <code>npm run dev</code> to use the made-up data.
          </Message>
        ) : index.status === "loading" || proof.status === "loading" ? (
          <Message>Loading&hellip;</Message>
        ) : selection.view === "proof" ? (
          <ProofPage index={index.data} proof={proof.data} />
        ) : selection.view === "guide" ? (
          <Guide index={index.data} proof={proof.data} selection={selection} />
        ) : (
          <Scouting index={index.data} proof={proof.data} selection={selection} />
        )}
      </main>
      <Footer view={selection.view} />
    </div>
  );
}

const VIEWS: readonly (readonly [View, string])[] = [
  ["cards", "Tendencies"],
  ["brief", "One-page brief"],
  ["proof", "Can you trust it?"],
  ["guide", "How to read this"],
];

function Navigation({ selection }: { readonly selection: Selection }) {
  return (
    <nav aria-label="Views" className="mt-4 flex flex-wrap gap-x-5 gap-y-1 border-b border-line print:hidden">
      {VIEWS.map(([view, label]) => (
        <a
          key={view}
          href={selectionHash({ ...selection, view })}
          aria-current={view === selection.view ? "page" : undefined}
          className="-mb-px border-b-2 border-transparent py-2 text-muted aria-[current=page]:border-accent aria-[current=page]:font-semibold aria-[current=page]:text-ink"
        >
          {label}
        </a>
      ))}
    </nav>
  );
}

interface ScoutingProps {
  readonly index: Index;
  readonly proof: Proof;
  readonly selection: Selection;
}

function Scouting({ index, proof, selection }: ScoutingProps) {
  const entry = index.teams.find((t) => t.id === selection.team);
  const maps = entry ? [...entry.maps].sort((a, b) => b.rounds - a.rounds) : [];
  // Changing opponent keeps the map if the new one has played it. Otherwise use its most played.
  const map = (maps.find((m) => m.map === selection.map) ?? maps[0])?.map;
  const team = useJson<TeamFile>(entry ? `teams/${entry.id}.json` : null);
  const league = useJson<LeagueMap>(map === undefined ? null : `maps/${map}.json`);

  return (
    <>
      {selection.team === null && <Welcome example={index.example} selection={selection} />}
      <div className="mt-6 space-y-4 print:hidden">
        <TeamPicker teams={index.teams} value={entry?.id ?? null} onChange={(id) => select({ ...selection, team: id, map: map ?? null })} />
        {entry && map !== undefined && (
          <MapPicker
            maps={maps}
            value={map}
            prepare={team.status === "ready" ? prepareCounts(team.data) : null}
            onChange={(next) => select({ ...selection, team: entry.id, map: next })}
          />
        )}
      </div>
      {!entry ? (
        <Message>
          {selection.team === null
            ? "Choose an opponent to see its tendencies."
            : "That opponent is not in this data. Choose another one."}
        </Message>
      ) : team.status === "failed" ? (
        <Message alert>This opponent's file could not be loaded.</Message>
      ) : team.status === "loading" || map === undefined ? (
        <Message>Loading&hellip;</Message>
      ) : selection.view === "brief" ? (
        <BriefSheet index={index} proof={proof} team={team.data} map={map} />
      ) : (
        <Brief index={index} proof={proof} team={team.data} map={map} league={league} />
      )}
    </>
  );
}

function prepareCounts(team: TeamFile): Map<string, number> {
  const counts = new Map<string, number>();
  for (const t of team.tendencies) {
    if (t.verdict === "Prepare") counts.set(t.map, (counts.get(t.map) ?? 0) + 1);
  }
  return counts;
}

function Message({ children, alert = false }: { readonly children: ReactNode; readonly alert?: boolean }) {
  return (
    <p role={alert ? "alert" : "status"} className="mt-8 text-muted">
      {children}
    </p>
  );
}

function Footer({ view }: { readonly view: View }) {
  return (
    <footer className="mt-12 space-y-2 border-t border-line pt-4 text-xs text-muted print:mt-2 print:space-y-0 print:pt-1 print:text-[6.5pt]">
      {(view === "cards" || view === "brief") && (
        <p>
          The league average includes this team's own rounds. {view === "cards" ? "Cards" : "Tendencies"} are ordered by
          verdict, then by expected gap compared with the smallest gap worth preparing for. Numbers are rounded, so a gap
          can differ slightly from the two averages shown. A full buy is a team loadout of 18,000 or more.
        </p>
      )}
      <p>{GRID_CREDIT}</p>
      <p>{RIOT_NOTICE}</p>
    </footer>
  );
}
