"""Builds a made-up match feed, supplement and lookup tables. Synthetic: no real teams, players or data."""
import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import zstandard

SID, GID = "1", "synthetic-game"
T1, T2 = "t1", "t2"
ATTACK_FIRST = {T1: "attacker", T2: "defender"}
SWAPPED = {T1: "defender", T2: "attacker"}
START_TIME = datetime(2025, 1, 1, tzinfo=timezone.utc)


def players(team, bench=0):
    return [f"{team}p{i}" for i in range(5 + bench)]


class Match:
    """A feed under construction. Each event gets its own envelope and moves the clock on a second."""

    def __init__(self):
        self.lines, self.seconds, self.game = [], 0, GID
        self.score = {T1: 0, T2: 0}

    def wait(self, seconds):
        self.seconds += seconds
        return self

    def add(self, kind, *, state=None, full=False, actor="x", target="x", actor_extra=None, correlation=None):
        n = len(self.lines)
        event = {
            "id": f"event-{n}", "includesFullState": full, "type": kind,
            "actor": {"id": actor, **(actor_extra or {})}, "target": {"id": target}, "seriesState": state}
        when = START_TIME + timedelta(seconds=self.seconds)
        self.lines.append({"correlationId": correlation or f"envelope-{n}",
                           "occurredAt": when.isoformat().replace("+00:00", "Z"), "events": [event]})
        self.seconds += 1
        return n

    def undo(self, n):
        """Roll back the event added as line n."""
        line = self.lines[n]
        old = line["events"][0]
        actor, _, rest = old["type"].partition("-")
        return self.add(f"{actor}-!{rest}", state=old["seriesState"], actor=old["actor"]["id"],
                        target=old["target"]["id"], correlation=line["correlationId"])

    def in_round(self, number):
        return {"games": [{"id": self.game, "segments": [{"sequenceNumber": number}]}]}

    def feed_start(self):
        return self.add("grid-started-feed")

    def feed_end(self):
        return self.add("grid-ended-feed")

    def round_start(self, number):
        return self.add("game-started-round", state=self.in_round(number))

    def freeze_end(self, number, sides=ATTACK_FIRST, bench=0, full=True, names=None):
        teams = [{
            "id": t, "name": (names or {}).get(t, f"Synthetic {t}"), "side": side, "score": self.score[t],
            "players": [{
                "id": p, "name": "Same Name", "character": {"id": "fake-agent"}, "loadoutValue": 3900, "money": 100,
                "currentArmor": 50, "inventory": {"items": [{"id": "fake-rifle"}]},
                "abilities": [{"id": "fake-smoke", "charges": 2}, {"id": "fake-ultimate"}],
                "ultimatePoints": 3, "position": {"x": 100.0, "y": 200.0},
            } for p in players(t, bench if t == T1 else 0)]} for t, side in sides.items()]
        state = self.in_round(number)
        state["games"][0]["teams"] = teams
        return self.add("round-ended-freezetime", state=state, full=full)

    def win(self, number, team, how="madeUpWin"):
        self.score[team] += 1
        return self.add("team-won-round", state=self.in_round(number), actor=team,
                        actor_extra={"state": {"round": {"winType": how}}})

    def play(self, number, team, sides=ATTACK_FIRST, **kwargs):
        self.round_start(number)
        self.freeze_end(number, sides, **kwargs)
        return self.win(number, team)

    def kill(self, number, killer, victim, kind="player-killed-player", located=True):
        where = {"state": {"game": {"position": {"x": 1.0, "y": 2.0}}}} if located else {"state": {}}
        return self.add(kind, state=self.in_round(number), actor=killer, target=victim, actor_extra={
            **where, "stateDelta": {"round": {"weaponKills": {"fake-rifle": 1}}}})

    def cast(self, player, ability="fake-smoke"):
        # As in the real feed, a cast does not say which round it is in.
        return self.add("player-used-ability", state={"games": [{"id": self.game}]}, actor=player, target=ability,
                        actor_extra={"state": {"game": {"position": {"x": 10.0, "y": 20.0}}}})

    def plant(self, number, actor):
        by = "team" if actor in (T1, T2) else "player"
        return self.add(f"{by}-completed-plantBomb", state=self.in_round(number), actor=actor, target="plantBomb",
                        actor_extra={"state": {"game": {"position": {"x": 5.0, "y": 6.0}}}})


def supplement_cast(match, n, quality="ok", in_grid=True, gap_ms=200, game=GID):
    at = {"position": {"x": 11.0, "y": 21.0, "z": 31.0}, "view": {"x": 0.6, "y": 0.0, "z": -0.8}}
    return {"game_id": game, "grid_event_id": match.lines[n]["events"][0]["id"] if in_grid else None,
            "in_grid": in_grid, "quality": quality, "interpolated": at,
            "frame_before": {"offset_ms": -gap_ms // 2}, "frame_after": {"offset_ms": gap_ms // 2}}


def _table(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)


def _zst(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = "\n".join(json.dumps(x, separators=(",", ":")) for x in lines)
    path.write_bytes(zstandard.compress(raw.encode()))


def write(root: Path, match, score, *, supplement=None, games=None):
    """Write a match as a tiny copy of the starter repo. `games` overrides rows of games.csv."""
    base = {"title": "val", "series_id": SID, "game_id": GID, "map": "fakemap", "patch": "0.1",
            "started_at": "2025-01-01T00:00:00Z", "session": 1, "session_valid": "True",
            "team1_id": T1, "team1_score": score[0], "team2_id": T2, "team2_score": score[1]}
    rows = [{**base, **g} for g in (games or [{}])]
    _table(root / "val" / "series.csv", [{"series_id": SID, "event": "Synthetic Cup"}])
    _table(root / "meta" / "games.csv", rows)
    _table(root / "meta" / "rosters.csv", [
        {"title": "val", "series_id": SID, "game_id": g, "player_id": p,
         "participation_status": "active" if p in players(t) else "inactive"}
        for g in {r["game_id"] for r in rows} for t in (T1, T2) for p in players(t, bench=2)])
    _zst(root / "val" / f"events_{SID}_grid.jsonl.zst", match.lines)
    if supplement is not None:
        _zst(root / "val-ability-supplements" / f"{SID}.jsonl.zst", supplement)
