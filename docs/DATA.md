# Match data

Source: https://github.com/cloud9esports/stl-hackathon-2026-grid-starter. Its `README.md`, `AGENTS.md` and `LICENSE.md` are the authority. Read those files in the local clone when in doubt.

## Files

- `val/series.csv`, `meta/*.csv`: start here to choose matches. No feed needed.
- `val/events_{seriesId}_grid.jsonl.zst`: one match, one JSON envelope per line. Stream it; never unpack everything (about 150 GB).
- `val-ability-supplements/{seriesId}.jsonl.zst`: exact cast position and aim. Join `grid_event_id` to the event's `id`.

## Fields used

| Need | Where |
| --- | --- |
| Loadout value, money, items, ability charges, all 10 positions | full state on `round-ended-freezetime` |
| Kills and weapon | `player-killed-player`; weapon in `actor.stateDelta.round.weaponKills` |
| Plant, defuse, explosion | `player-completed-plantBomb`, `-defuseBomb`, `-explodeBomb` |
| Round winner and how | `team-won-round`, `actor.state.round.winType` |
| Ability cast | `player-used-ability` |
| Round clock | event time minus the `round-ended-freezetime` time |

## Traps

- `seriesState` is partial unless `includesFullState` is true. Missing does not mean deleted.
- Drop games rolled back by `series-!started-game`.
- Skip games where `session_valid` in `meta/games.csv` is not `True`.
- Three files hold two sessions. Reset state at each `grid-started-feed`.
- Use supplement casts with `quality == "ok"` and `in_grid == true`.
- Join on IDs, not names. Teams get renamed and some share a name.
- VCT Americas 2025 was sampled once a second, so cast positions there are rougher.
- Rounds 1 and 13 are pistol rounds. Leave them out of buy-based measures.
- Units are centimetres. `view` is a 3D direction vector.

## Not in the data

Ability landing points, continuous player movement, line of sight, ability prices, voice calls, intent, broadcast timestamps, and named bomb sites (sites are inferred by grouping plant positions).

## Coverage

VCT is 2025 only. All 2026 data is Game Changers, up to early September. Cloud9 GC has 21 valid maps, so pick a demo opponent with more.
