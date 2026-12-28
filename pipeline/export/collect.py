"""Adds up what the engine does not keep: grouped map cells, Operator counts and rounds to review.

Exact positions go in and only the cell numbers are kept.
"""
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

from pipeline.engine.measures import EARLY_ABILITIES, OPERATOR, Key, Side, early_casts, observe
from pipeline.export.schema import Cell, CellCounts, MapTotals, Moment, ReviewRound, SideTotals
from pipeline.schema import Round

CELL_CM = 2000  # 20 m, the size tested in docs/FINDINGS.md
MIN_REVIEW, MAX_REVIEW = 3, 8
PER_MATCH = 2  # so one match does not fill the whole list


@dataclass(slots=True)
class Places:
    """Positions grouped into grid squares."""
    total: int = 0
    cells: Counter[tuple[int, int]] = field(default_factory=Counter)

    def add(self, position: tuple[float, ...] | None) -> None:
        self.total += 1
        if position is not None:
            self.cells[int(position[0] // CELL_CM), int(position[1] // CELL_CM)] += 1

    def export(self) -> CellCounts:
        return CellCounts(self.total, self.cells.total(), tuple(Cell(x, y, n) for (x, y), n in sorted(self.cells.items())))


@dataclass(slots=True)
class Totals:
    rounds: int = 0
    full_buys: int = 0
    operators: int = 0
    operator_kills: Places = field(default_factory=Places)
    early: Places = field(default_factory=Places)

    def export(self) -> SideTotals:
        return SideTotals(self.rounds, self.full_buys, self.operators, self.operator_kills.export(), self.early.export())


@dataclass(frozen=True, slots=True)
class Seen:
    """One round of evidence for one habit."""
    started_at: str
    series_id: str
    game_id: str
    review: ReviewRound


class Collector:
    def __init__(self) -> None:
        self._league: dict[tuple[str, Side], Totals] = defaultdict(Totals)
        self._team: dict[tuple[str, str, Side], Totals] = defaultdict(Totals)
        self._seen: dict[Key, list[Seen]] = defaultdict(list)

    def watch(self, rounds: Iterable[Round]) -> Iterator[Round]:
        """Passes the rounds on unchanged, so the data is read only once."""
        for r in rounds:
            self.add(r)
            yield r

    def add(self, r: Round) -> None:
        values = dict(observe(r))
        team_of = {p.id: p.team_id for p in r.players}
        sides: tuple[tuple[Side, str], ...] = (("attack", r.attacker.id), ("defence", r.defender.id))
        for side, team in sides:
            held = values.get(Key(team, r.map, side, OPERATOR.id))  # None unless it was a full buy
            kills = sorted((k for k in r.kills if k.weapon == "operator" and team_of.get(k.killer_id) == team
                            and team_of.get(k.victim_id, team) != team), key=lambda k: k.t)
            casts = early_casts(r, team)
            for totals in (self._league[r.map, side], self._team[team, r.map, side]):
                totals.rounds += 1
                totals.full_buys += held is not None
                totals.operators += held == 1
                for k in kills:
                    totals.operator_kills.add(k.killer_position)
                for c in casts:
                    totals.early.add(c.position)
            if held is not None:
                self._remember(r, team, side, OPERATOR.id, held, "first Operator kill",
                               kills[0].t if kills and held else None)
            self._remember(r, team, side, EARLY_ABILITIES.id, len(casts), "first early ability",
                           min((c.t for c in casts), default=None))

    def _remember(self, r: Round, team: str, side: Side, measure: str, value: float, moment: Moment,
                  t: float | None) -> None:
        us, them = (r.attacker, r.defender) if side == "attack" else (r.defender, r.attacker)
        self._seen[Key(team, r.map, side, measure)].append(Seen(
            r.map_started_at, r.series_id, r.game_id,
            ReviewRound(r.map_started_at[:10], r.event, them.name, r.number, us.score_before, them.score_before,
                        float(value), None if t is None else moment, None if t is None else round(t, 1))))

    def matching(self, key: Key, league_average: float, above: bool) -> list[Seen]:
        """Rounds on the same side of the league average as the team's gap, newest first."""
        found = [s for s in self._seen[key] if s.review.value != league_average
                 and (s.review.value > league_average) == above]
        found.sort(key=lambda s: s.review.round)
        found.sort(key=lambda s: (s.started_at, s.series_id, s.game_id), reverse=True)
        return found

    def league_maps(self) -> list[MapTotals]:
        return [MapTotals(m, self._league[m, "attack"].export(), self._league[m, "defence"].export())
                for m in sorted({m for m, _ in self._league})]

    def team_maps(self, team: str) -> tuple[MapTotals, ...]:
        maps = sorted({m for t, m, _ in self._team if t == team})
        return tuple(MapTotals(m, self._team[team, m, "attack"].export(), self._team[team, m, "defence"].export())
                     for m in maps)


def pick(matching: list[Seen]) -> tuple[ReviewRound, ...]:
    """The newest rounds, at most two per match unless that leaves fewer than three."""
    used: Counter[str] = Counter()
    first, spare = [], []
    for s in matching:
        used[s.series_id] += 1
        (first if used[s.series_id] <= PER_MATCH else spare).append(s)
    chosen = first[:MAX_REVIEW]
    chosen += spare[:max(0, MIN_REVIEW - len(chosen))]
    return tuple(s.review for s in chosen)
