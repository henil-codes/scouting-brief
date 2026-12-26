"""Turns raw rounds into clean records. Every round left out is counted with its reason."""
from collections import Counter
from dataclasses import dataclass, field

from pipeline.feed import CAST, DEFUSES, EXPLOSIONS, KILLS, PLANTS, WIN, Feed, Json, RawEvent, RawRound, position
from pipeline.schema import Cast, Kill, Plant, Player, Round, Team
from pipeline.supplement import Supplement
from pipeline.tables import GameInfo, Tables


@dataclass(slots=True)
class Cleaned:
    rounds: list[Round] = field(default_factory=list)
    dropped: Counter[str] = field(default_factory=Counter)
    score_mismatches: list[str] = field(default_factory=list)  # game ids


def clean_series(series_id: str, feed: Feed, supplement: Supplement, tables: Tables) -> Cleaned:
    out = Cleaned()
    games: dict[tuple[int, str], list[RawRound]] = {}
    for key, r in sorted(feed.rounds.items()):
        if r.state is None and not r.of(WIN):
            continue  # rolled back and never replayed
        games.setdefault((key.session, key.game_id), []).append(r)

    for (session, game_id), rounds in games.items():
        info = tables.games.get((series_id, session, game_id))
        if (session, game_id) in feed.abandoned:
            out.dropped["map restarted under a new id"] += len(rounds)
        elif info is None:
            out.dropped["map not in games.csv"] += len(rounds)
        elif not info.valid:
            out.dropped["session marked invalid"] += len(rounds)
        else:
            _clean_game(series_id, rounds, info, supplement, tables, out)
    # Every valid map in the table should have been found and should add up.
    seen = {(s, g) for s, g in games if (s, g) not in feed.abandoned}
    out.score_mismatches += [
        g for (sid, s, g), info in tables.games.items() if sid == series_id and info.valid and (s, g) not in seen]
    out.rounds.sort(key=lambda r: (r.map_started_at, r.game_id, r.number))
    return out


def _clean_game(series_id: str, rounds: list[RawRound], info: GameInfo, supplement: Supplement,
                tables: Tables, out: Cleaned) -> None:
    score: Counter[str] = Counter()
    first_attacker: str | None = None
    swapped = False
    for r in rounds:
        wins = r.of(WIN)
        if not wins:
            out.dropped["void round, no winner"] += 1
            continue
        winner = wins[-1]
        before = dict(score)
        score[winner.actor["id"]] += 1
        if r.state is None or r.start is None:
            out.dropped["no state at the end of freeze time"] += 1
            continue
        sides: dict[str, Json] = {t["side"]: t for t in r.state["teams"]}
        if set(sides) != {"attacker", "defender"}:
            out.dropped["sides unclear"] += 1
            continue
        attacker = sides["attacker"]["id"]
        first_attacker = first_attacker or attacker
        # The second pistol round is the first one after the sides swap, not always round 13.
        # In overtime the sides swap again, but those rounds are not pistol rounds.
        swap = not swapped and attacker != first_attacker
        swapped = swapped or swap
        number = sum(score.values())

        players = tuple(
            _player(q, team["id"]) for team in r.state["teams"] for q in team["players"]
            if (series_id, r.key.game_id, q["id"]) in tables.active)
        if Counter(p.team_id for p in players) != {t["id"]: 5 for t in r.state["teams"]}:
            out.dropped["not five active players a side"] += 1
            continue

        start = r.start.timestamp()
        won_at = round(winner.at - start, 3)

        def last(kinds: set[str]) -> float | None:
            found = r.of(kinds)
            return round(found[-1].at - start, 3) if found else None

        out.rounds.append(Round(
            series_id=series_id, game_id=r.key.game_id, session=r.key.session, event=tables.events[series_id],
            map=info.map, patch=info.patch, map_started_at=info.started_at, freeze_ended_at=r.start.isoformat(),
            number=number, feed_number=r.key.number, pistol=number == 1 or swap, awarded=r.awarded,
            low_rate_positions=r.key.game_id in supplement.low_rate_games,
            attacker=_team(sides["attacker"], before), defender=_team(sides["defender"], before), players=players,
            winner_id=winner.actor["id"], win_type=(winner.actor["state"].get("round") or {}).get("winType"),
            won_at=won_at,
            kills=tuple(_kill(e, start) for e in r.of(KILLS)),
            casts=tuple(_cast(e, start, supplement) for e in r.of(CAST)),
            plant=_plant(r.of(PLANTS), start, won_at),
            defused_at=last(DEFUSES), exploded_at=last(EXPLOSIONS)))
    if {t: score[t] for t in info.score} != info.score or set(score) - set(info.score):
        out.score_mismatches.append(rounds[0].key.game_id)


def _team(t: Json, before: dict[str, int]) -> Team:
    # Counted from the wins: the feed's own score already includes this round if it was awarded.
    return Team(t["id"], t["name"], before.get(t["id"], 0))


def _player(q: Json, team_id: str) -> Player:
    p = q.get("position")
    return Player(
        id=q["id"], name=q["name"], team_id=team_id, agent=q["character"]["id"],
        loadout_value=q["loadoutValue"], money=q["money"], armor=q["currentArmor"],
        items=tuple(i["id"] for i in q["inventory"]["items"]),
        ability_charges={a["id"]: a.get("charges") for a in q["abilities"]},
        ultimate_points=q.get("ultimatePoints"), position=(p["x"], p["y"]) if p else None)


def _kill(e: RawEvent, start: float) -> Kill:
    kind, weapons = KILLS[e.kind]
    used = (e.actor.get("stateDelta", {}).get("round") or {}).get(weapons) or {}
    return Kill(round(e.at - start, 3), kind, e.actor["id"], e.target["id"], next(iter(used), None),
                position(e.actor), position(e.target))


def _cast(e: RawEvent, start: float, supplement: Supplement) -> Cast:
    exact, view = supplement.casts.get(e.event_id, (None, None))
    return Cast(round(e.at - start, 3), e.actor["id"], e.target["id"], position(e.actor), exact, view)


def _plant(events: list[RawEvent], start: float, won_at: float) -> Plant | None:
    if not events:
        return None
    # Prefer the player's event if the feed has both.
    e = next((e for e in events if e.kind.startswith("player-")), events[0])
    by_player = e.kind.startswith("player-")
    t = round(e.at - start, 3)
    return Plant(t, e.actor["id"] if by_player else None, position(e.actor) if by_player else None, t > won_at)
