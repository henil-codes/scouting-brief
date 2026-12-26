"""Reads one match feed and groups its events by round. No rounds are judged or dropped here."""
import io
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, NamedTuple

import orjson
import zstandard

from pipeline.schema import XY, KillKind

Json = dict[str, Any]

KILLS: dict[str, tuple[KillKind, str]] = {
    "player-killed-player": ("kill", "weaponKills"),
    "player-teamkilled-player": ("teamkill", "weaponTeamkills"),
    "player-selfkilled-player": ("selfkill", ""),
}
# Around 1 plant in 80 is credited to the team only, with no player event.
PLANTS = {"player-completed-plantBomb", "team-completed-plantBomb"}
DEFUSES = {"player-completed-defuseBomb", "team-completed-defuseBomb"}
EXPLOSIONS = {"player-completed-explodeBomb", "team-completed-explodeBomb"}
WIN = "team-won-round"
CAST = "player-used-ability"
# Events that a later "!" event can take back.
UNDOABLE = {*KILLS, *PLANTS, *DEFUSES, *EXPLOSIONS, WIN, CAST}
# Lines with no event we use are skipped before parsing, which is most of the file.
# If this ever matched nothing, the missing grid-ended-feed would fail the match loudly.
USED = re.compile(
    rb'"type":"(?:(?:player|team)-!?(?:(?:self|team)?killed-player|used-ability|won-round'
    rb'|completed-(?:plant|defuse|explode)Bomb)|round-!?ended-freezetime|game-!?started-round'
    rb'|series-!started-game|grid-(?:started|ended)-feed)"')


class RoundKey(NamedTuple):
    session: int
    game_id: str
    number: int


@dataclass(frozen=True, slots=True, eq=False)
class RawEvent:
    """A kill, cast, plant, defuse, explosion or win, at an absolute time in seconds."""
    at: float
    kind: str
    event_id: str
    actor: Json
    target: Json


@dataclass(slots=True)
class RawRound:
    key: RoundKey
    state: Json | None = None  # the game at the end of freeze time; None until then
    start: datetime | None = None
    awarded: bool = False  # won before its freeze time ended
    events: list[RawEvent] = field(default_factory=list)

    def of(self, kinds: str | set[str] | dict[str, Any]) -> list[RawEvent]:
        kinds = {kinds} if isinstance(kinds, str) else kinds
        return [e for e in self.events if e.kind in kinds]


@dataclass(slots=True)
class Feed:
    rounds: dict[RoundKey, RawRound] = field(default_factory=dict)
    abandoned: set[tuple[int, str]] = field(default_factory=set)  # (session, game id) rolled back by the feed


def position(actor: Json) -> XY | None:
    p = (actor.get("state", {}).get("game") or {}).get("position")
    return (p["x"], p["y"]) if p else None


def read_lines(path: Path) -> Iterator[bytes]:
    with zstandard.open(path, "rb") as f:
        yield from io.BufferedReader(f, 1 << 22)


class FeedReader:
    """Applies events in order.

    When officials roll a match back, the feed replays the undone events in reverse as "!"
    events. Each one has the correlation id, actor and target of the event it cancels.
    """

    def __init__(self) -> None:
        self.feed = Feed()
        self.session = 0
        self.ended = False
        self._open: list[RawRound] = []  # rounds started so far in this session; the last one is live
        self._log: dict[tuple[str, str, str, str], list[tuple[RawRound, RawEvent]]] = {}

    def envelope(self, envelope: Json) -> None:
        when = datetime.fromisoformat(envelope["occurredAt"])
        for event in envelope["events"]:
            self._event(event, when, envelope["correlationId"])

    def _event(self, x: Json, when: datetime, correlation: str) -> None:
        kind: str = x["type"]
        if kind == "grid-started-feed":
            self.session += 1
            self.ended = False
            self._open.clear()
            self._log.clear()
        elif kind == "grid-ended-feed":
            self.ended = True
        elif kind == "series-!started-game":
            self.feed.abandoned.add((self.session, x["target"]["id"]))
        elif kind == "game-started-round":
            self._open.append(self._round(x))
        elif kind == "game-!started-round":
            if self._open:
                self._open.pop()
        elif kind == "round-ended-freezetime":
            self._freeze_ended(x, when)
        elif kind == "round-!ended-freezetime":
            r = self._round(x)
            r.state = r.start = None
        elif kind in UNDOABLE:
            self._record(x, when, correlation)
        elif "-!" in kind and kind.replace("-!", "-") in UNDOABLE:
            self._undo(x, kind.replace("-!", "-"), correlation)

    def _round(self, x: Json) -> RawRound:
        """The round that an event names in its own state."""
        game = x["seriesState"]["games"][-1]
        segments = game.get("segments")
        if not segments:
            raise ValueError(f"{x['type']} without a round number")
        key = RoundKey(self.session, game["id"], segments[-1]["sequenceNumber"])
        return self.feed.rounds.setdefault(key, RawRound(key))

    def _freeze_ended(self, x: Json, when: datetime) -> None:
        # Only a full state lists everything, so a missing item or player really is absent.
        if x.get("includesFullState") is not True:
            raise ValueError("round-ended-freezetime without a full state")
        r = self._round(x)
        if r.state is not None:
            raise ValueError(f"round {r.key.number} started twice without a rollback")
        r.state, r.start = x["seriesState"]["games"][-1], when
        # Go by order: in the real feed both events can carry the same timestamp.
        r.awarded = bool(r.of(WIN))
        if not self._open or self._open[-1] is not r:
            self._open.append(r)

    def _record(self, x: Json, when: datetime, correlation: str) -> None:
        kind = x["type"]
        if kind == CAST:
            # Casts carry no round number, so they belong to the round that is live.
            game_id = x["seriesState"]["games"][-1]["id"]
            if not self._open or self._open[-1].key.game_id != game_id:
                return
            r = self._open[-1]
        else:
            r = self._round(x)
        event = RawEvent(when.timestamp(), kind, x["id"], x["actor"], x["target"])
        r.events.append(event)
        self._log.setdefault((correlation, kind, x["actor"]["id"], x["target"]["id"]), []).append((r, event))

    def _undo(self, x: Json, kind: str, correlation: str) -> None:
        done = self._log.get((correlation, kind, x["actor"]["id"], x["target"]["id"]))
        if done:
            r, event = done.pop()
            r.events.remove(event)
        elif kind != CAST:  # casts outside a round are never recorded
            raise ValueError(f"{x['type']} does not match an earlier event")


def read_feed(path: Path) -> Feed:
    reader = FeedReader()
    for line in read_lines(path):
        if USED.search(line):
            reader.envelope(orjson.loads(line))
    if not reader.ended:
        raise ValueError("feed stops before grid-ended-feed (truncated file?)")
    return reader.feed
