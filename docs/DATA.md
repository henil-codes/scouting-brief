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
| Active or bench player | `participation_status` in `meta/rosters.csv` |
| Round clock | event time minus the `round-ended-freezetime` time |

## Traps

- `seriesState` is partial unless `includesFullState` is true. Missing does not mean deleted.
- Drop games rolled back by `series-!started-game`.
- Skip games where `session_valid` in `meta/games.csv` is not `True`.
- Three files hold two sessions. Reset state at each `grid-started-feed`.
- Use supplement casts with `quality == "ok"` and `in_grid == true`.
- Join on IDs, not names. Teams get renamed and some share a name.
- VCT Americas 2025 was mostly sampled once a second, so cast positions there are rougher. 33 of its Stage 2 maps have the normal rate, so check each map's sample gap, not the event name.
- Pistol rounds are round 1 and the first round after the sides swap. That is usually round 13, but it is 14 or 15 in 11 maps, so do not hard-code it. Leave pistol rounds out of buy-based measures.
- Bench players are listed in the round state, so some rounds show 11 or 12 people. Keep only players whose `participation_status` is `active` in `meta/rosters.csv`, matched on series, game and player. Dropping those rounds instead loses 47 valid maps.
- Void rounds have no winner and do not count in the score, but they use up a round number. Skip them and renumber.
- A few rounds are awarded without being played. Their `team-won-round` arrives before `round-ended-freezetime`, so attach each win to the round number in its own state, not to the latest round seen. The score at the end of freeze time already includes the point.
  Both events can have the same timestamp, so go by their order in the feed.
- Wins can be rolled back by `team-!won-round`. Kills, casts, plants, defuses and round starts can be rolled back too, by the matching `!` event. It has a new `id` but the same `correlationId`, actor and target as the event it cancels.
- Some plants (513 rounds) are credited only to the team, by `team-completed-plantBomb`. They have no player or position. Explosions can be too.
- 1,608 plants come after the round was already won, so they say nothing about post-plant play. The clean records mark them `after_win`.
- `player-used-ability` has no round number. Casts between `game-started-round` and the end of freeze time are for the round about to start.
- Units are centimetres. `view` is a 3D direction vector.

## Not in the data

Ability landing points, continuous player movement, line of sight, ability prices, voice calls, intent, broadcast timestamps, and named bomb sites (sites are inferred by grouping plant positions).

## Coverage

VCT is 2025 only. All 2026 data is Game Changers, up to early September. Cloud9 GC has 21 valid maps, so pick a demo opponent with more.
