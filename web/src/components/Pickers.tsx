import type { MapRounds, TeamEntry } from "../data/types";
import { formatCount, mapName, teamLabels } from "../lib/format";

interface TeamPickerProps {
  readonly teams: readonly TeamEntry[];
  readonly value: string | null;
  readonly onChange: (id: string) => void;
}

export function TeamPicker({ teams, value, onChange }: TeamPickerProps) {
  const labels = teamLabels(teams);
  return (
    <label className="block max-w-md">
      <span className="mb-1 block text-sm font-semibold">Opponent</span>
      <select
        className="w-full rounded-md border border-line bg-surface px-3 py-2 text-base"
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value)}
      >
        <option value="" disabled>
          Choose an opponent
        </option>
        {teams.map((t) => (
          <option key={t.id} value={t.id}>
            {labels.get(t.id)}
          </option>
        ))}
      </select>
    </label>
  );
}

interface MapPickerProps {
  /** Most played first. */
  readonly maps: readonly MapRounds[];
  readonly value: string;
  /** How many tendencies to prepare for on each map. Null while the team is loading. */
  readonly prepare: ReadonlyMap<string, number> | null;
  readonly onChange: (map: string) => void;
}

export function MapPicker({ maps, value, prepare, onChange }: MapPickerProps) {
  return (
    <fieldset>
      <legend className="mb-1 text-sm font-semibold">Map</legend>
      <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
        {maps.map(({ map, rounds }) => (
          <label
            key={map}
            className="cursor-pointer rounded-md border border-line bg-surface px-3 py-2 text-sm has-checked:border-accent has-checked:ring-1 has-checked:ring-accent has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-accent"
          >
            <input
              type="radio"
              name="map"
              className="sr-only"
              checked={map === value}
              onChange={() => onChange(map)}
            />
            <span className="block font-semibold">{mapName(map)}</span>
            <span className="block text-muted">
              {formatCount(rounds)} rounds
              {prepare !== null && `, ${prepare.get(map) ?? 0} to prepare`}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
