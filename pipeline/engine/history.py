"""Walks through the matches in date order. Each case sees only matches that came before it."""
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

from pipeline.engine.measures import Key, Match, Tally

MIN_LEAGUE_ROUNDS = 100  # below this the league average itself is a guess, as in research/


@dataclass(frozen=True, slots=True)
class Past:
    """What is known about one habit before a match."""
    league: float | None  # None when the league has too few rounds on this map and side
    league_rounds: int
    rounds: int
    total: float

    @property
    def raw(self) -> float:
        return self.total / self.rounds


@dataclass(frozen=True, slots=True)
class Case:
    """One habit of one team, known from earlier matches, and what happened in the next one."""
    key: Key
    series_id: str
    past: Past
    rounds: int
    mean: float
    squares: float


@dataclass(slots=True)
class History:
    league: dict[tuple[str, str, str], Tally] = field(default_factory=lambda: defaultdict(Tally))
    team: dict[Key, Tally] = field(default_factory=lambda: defaultdict(Tally))
    matches: dict[Key, list[Match]] = field(default_factory=lambda: defaultdict(list))

    def past(self, key: Key) -> Past:
        league = self.league.get((key.map, key.side, key.measure), Tally())
        team = self.team.get(key, Tally())
        known = league.rounds >= MIN_LEAGUE_ROUNDS
        return Past(league.mean if known else None, league.rounds, team.rounds, team.total)

    def add(self, match: Match) -> None:
        for key, new in match.tallies.items():
            for t in (self.league[key.map, key.side, key.measure], self.team[key]):
                t.rounds += new.rounds
                t.total += new.total
                t.squares += new.squares
            self.matches[key].append(match)


def split(matches: Sequence[Match]) -> tuple[Sequence[Match], Sequence[Match]]:
    """Earlier matches, where everything is chosen, and later ones, used only for scoring."""
    half = len(matches) // 2
    return matches[:half], matches[half:]


def walk(matches: Sequence[Match], history: History) -> list[Case]:
    """Predictable cases in these matches. Adds each match to `history` only after using it."""
    cases = []
    for m in matches:
        for key, now in m.tallies.items():
            past = history.past(key)
            if past.league is not None and past.rounds:
                cases.append(Case(key, m.series_id, past, now.rounds, now.mean, now.squares))
        history.add(m)
    return cases
