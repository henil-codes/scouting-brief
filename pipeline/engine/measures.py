"""What is measured in each round, added up per team, map, side and match."""
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Literal

from pipeline.schema import Cast, Round

Side = Literal["attack", "defence"]

FULL_BUY = 18_000  # team loadout value; a judgement call, see docs/FINDINGS.md
EARLY_SECONDS = 20
FIRST_KILL_CAP = 100.0  # seconds; stops a rare very late kill from swinging an average


@dataclass(frozen=True, slots=True)
class Measure:
    id: str
    label: str
    unit: str
    verdict: bool  # False: context only, never gets a verdict


OPERATOR = Measure("operator", "Operator held on a full buy", "share of full-buy rounds", True)
EARLY_ABILITIES = Measure("early_abilities", "Abilities used in the first 20 s", "abilities per round", True)
FIRST_KILL = Measure("first_kill_time", "Time of first kill", "seconds", False)
PLANT = Measure("plant_time", "Time of plant", "seconds", False)
MEASURES = {m.id: m for m in (OPERATOR, EARLY_ABILITIES, FIRST_KILL, PLANT)}


@dataclass(frozen=True, slots=True, order=True)
class Key:
    """One possible habit of one team."""
    team_id: str
    map: str
    side: Side
    measure: str


@dataclass(slots=True)
class Tally:
    rounds: int = 0
    total: float = 0.0
    squares: float = 0.0  # sum of squared values, needed for the error on single rounds

    def add(self, value: float) -> None:
        self.rounds += 1
        self.total += value
        self.squares += value * value

    @property
    def mean(self) -> float:
        return self.total / self.rounds


@dataclass(slots=True)
class Match:
    series_id: str
    started_at: str
    tallies: dict[Key, Tally] = field(default_factory=dict)
    rosters: dict[str, set[str]] = field(default_factory=dict)  # team id -> players who played
    names: dict[str, str] = field(default_factory=dict)  # team id -> name at the time


def early_casts(r: Round, team_id: str) -> list[Cast]:
    """Abilities used by the team's active players in the first 20 seconds."""
    active = {p.id for p in r.players if p.team_id == team_id}
    return [c for c in r.casts if 0 <= c.t <= EARLY_SECONDS and c.player_id in active]


def observe(r: Round) -> list[tuple[Key, float]]:
    """The values one round adds. A measure that does not apply to the round adds nothing."""
    team_of = {p.id: p.team_id for p in r.players}
    # Only kills between the two teams, by and of active players. This leaves out teamkills.
    fights = [k.t for k in r.kills if k.killer_id in team_of and k.victim_id in team_of
              and team_of[k.killer_id] != team_of[k.victim_id]]
    out: list[tuple[Key, float]] = []
    sides: tuple[tuple[Side, str], ...] = (("attack", r.attacker.id), ("defence", r.defender.id))
    for side, team in sides:
        mine = [p for p in r.players if p.team_id == team]
        if not r.pistol and sum(p.loadout_value for p in mine) >= FULL_BUY:
            out.append((Key(team, r.map, side, OPERATOR.id), float(any("operator" in p.items for p in mine))))
        out.append((Key(team, r.map, side, EARLY_ABILITIES.id), float(len(early_casts(r, team)))))
        if fights:
            out.append((Key(team, r.map, side, FIRST_KILL.id), min(*fights, FIRST_KILL_CAP)))
    # Plants the feed credits only to a team are left out, as in docs/FINDINGS.md.
    if r.plant and r.plant.player_id is not None:
        out.append((Key(r.attacker.id, r.map, "attack", PLANT.id), r.plant.t))
    return out


def by_match(rounds: Iterable[Round]) -> list[Match]:
    """One entry per match, oldest first."""
    found: dict[str, Match] = {}
    for r in rounds:
        m = found.setdefault(r.series_id, Match(r.series_id, r.map_started_at))
        m.started_at = min(m.started_at, r.map_started_at)
        for key, value in observe(r):
            m.tallies.setdefault(key, Tally()).add(value)
        m.names.update({t.id: t.name for t in (r.attacker, r.defender)})
        for p in r.players:
            m.rosters.setdefault(p.team_id, set()).add(p.id)
    return sorted(found.values(), key=lambda m: (m.started_at, m.series_id))
