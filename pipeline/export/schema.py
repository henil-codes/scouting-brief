"""The shape of the app's JSON files. `web/src/data/types.ts` describes the same shape and explains each field.

Change both together. `scripts/check_types.py` checks the files against the TypeScript types.
"""
from dataclasses import dataclass
from typing import Literal

from pipeline.engine.evaluate import Comparison, Prediction, Score
from pipeline.engine.measures import Measure, Side
from pipeline.engine.verdict import Reason, Verdict

Moment = Literal["first Operator kill", "first early ability"]


@dataclass(frozen=True, slots=True)
class MapRounds:
    map: str
    rounds: int


@dataclass(frozen=True, slots=True)
class TeamEntry:
    id: str
    name: str
    newest_match: str
    maps: tuple[MapRounds, ...]


@dataclass(frozen=True, slots=True)
class Example:
    team: str
    map: str


@dataclass(frozen=True, slots=True)
class Index:
    """index.json"""
    synthetic: bool
    newest_match: str
    cell_size_m: int
    measures: tuple[Measure, ...]
    maps: tuple[MapRounds, ...]
    teams: tuple[TeamEntry, ...]
    example: Example | None


@dataclass(frozen=True, slots=True)
class Cell:
    x: int
    y: int
    count: int


@dataclass(frozen=True, slots=True)
class CellCounts:
    total: int
    located: int
    cells: tuple[Cell, ...]


@dataclass(frozen=True, slots=True)
class SideTotals:
    rounds: int
    full_buy_rounds: int
    operator_rounds: int
    operator_kills: CellCounts
    early_abilities: CellCounts


@dataclass(frozen=True, slots=True)
class MapTotals:
    """maps/{map}.json holds one of these for the league. A team file holds one per map."""
    map: str
    attack: SideTotals
    defence: SideTotals


@dataclass(frozen=True, slots=True)
class ReviewRound:
    date: str
    event: str
    opponent: str
    round: int
    score: int
    opponent_score: int
    value: float
    moment: Moment | None
    seconds: float | None


@dataclass(frozen=True, slots=True)
class Tendency:
    map: str
    side: Side
    measure: str
    verdict: Verdict | None
    reason: Reason | None
    team_average: float
    team_rounds: int
    league_average: float | None
    league_rounds: int
    raw_gap: float | None
    expected_gap: float | None
    shared_players: float
    evidence_age_days: float
    warnings: tuple[str, ...]
    matching_rounds: int | None
    rounds_to_review: tuple[ReviewRound, ...]


@dataclass(frozen=True, slots=True)
class TeamFile:
    """teams/{id}.json"""
    id: str
    name: str
    newest_match: str
    tendencies: tuple[Tendency, ...]
    maps: tuple[MapTotals, ...]


@dataclass(frozen=True, slots=True)
class CutoffRow:
    measure: str
    side: Side
    k: int
    noticeable: float
    prepare: float | None
    ignore: float


@dataclass(frozen=True, slots=True)
class Proof:
    """proof.json"""
    earlier_matches: int
    later_matches: int
    min_rounds: int
    prepare_target: float
    cutoffs: tuple[CutoffRow, ...]
    predictions: tuple[Prediction, ...]
    verdicts: tuple[Score, ...]
    comparison: Comparison | None
