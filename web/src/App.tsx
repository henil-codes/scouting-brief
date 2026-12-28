import type { ReactNode } from "react";
import { Brief } from "./components/Brief";
import { MapPicker, TeamPicker } from "./components/Pickers";
import type { Index, LeagueMap, Proof, TeamFile } from "./data/types";
import { useJson } from "./data/useJson";
import { select, useSelection } from "./lib/selection";

export function App() {
  const index = useJson<Index>("index.json");
  const proof = useJson<Proof>("proof.json");
  return (
    <div className="mx-auto max-w-4xl px-4 py-6 sm:py-10">
      {index.status === "ready" && index.data.synthetic && (
        <p role="note" className="mb-6 rounded-md border border-dashed border-muted px-3 py-2 text-sm">
          <strong>Synthetic data.</strong> Every team, map, event and number here is made up.
        </p>
      )}
      <header>
        <h1 className="text-2xl font-bold">Scouting brief</h1>
        <p className="mt-1 text-muted">Which opponent tendencies are likely to repeat next match, and which are not.</p>
      </header>
      <main>
        {index.status === "failed" || proof.status === "failed" ? (
          <Message alert>
            The data files could not be loaded. Create them with <code>python -m pipeline.export</code>, or run{" "}
            <code>npm run dev</code> to use the made-up data.
          </Message>
        ) : index.status === "loading" || proof.status === "loading" ? (
          <Message>Loading&hellip;</Message>
        ) : (
          <Scouting index={index.data} proof={proof.data} />
        )}
      </main>
      <Footer />
    </div>
  );
}

function Scouting({ index, proof }: { readonly index: Index; readonly proof: Proof }) {
  const selection = useSelection();
  const entry = index.teams.find((t) => t.id === selection.team);
  const maps = entry ? [...entry.maps].sort((a, b) => b.rounds - a.rounds) : [];
  // Changing opponent keeps the map if the new one has played it. Otherwise use its most played.
  const map = (maps.find((m) => m.map === selection.map) ?? maps[0])?.map;
  const team = useJson<TeamFile>(entry ? `teams/${entry.id}.json` : null);
  const league = useJson<LeagueMap>(map === undefined ? null : `maps/${map}.json`);

  return (
    <>
      <div className="mt-6 space-y-4">
        <TeamPicker teams={index.teams} value={entry?.id ?? null} onChange={(id) => select(id, map ?? null)} />
        {entry && map !== undefined && (
          <MapPicker
            maps={maps}
            value={map}
            prepare={team.status === "ready" ? prepareCounts(team.data) : null}
            onChange={(next) => select(entry.id, next)}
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

function Footer() {
  return (
    <footer className="mt-12 space-y-2 border-t border-line pt-4 text-xs text-muted">
      <p>
        The league average includes this team's own rounds. Cards are ordered by verdict, then by expected gap compared
        with the smallest gap worth preparing for. Numbers are rounded, so a gap can differ slightly from the two
        averages shown. A full buy is a team loadout of 18,000 or more.
      </p>
      <p>Match data is provided by GRID.</p>
      <p>
        This project isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone
        officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties
        are trademarks or registered trademarks of Riot Games, Inc.
      </p>
    </footer>
  );
}
