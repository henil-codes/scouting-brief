"""Every team's habits as they stand after the newest match, with verdicts and warnings."""
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from pipeline.engine.history import History
from pipeline.engine.measures import MEASURES, Key, Match
from pipeline.engine.verdict import Settings, judge

ROSTER_CHANGED = 3  # warn when, on average, this many or fewer of the five players are the same
OLD_DAYS = 180  # warn when the evidence is this old on average


@dataclass(frozen=True, slots=True)
class Card:
    team_id: str
    team: str
    map: str
    side: str
    measure: str
    verdict: str | None  # None for timing, which is context only
    reason: str | None
    team_average: float
    team_rounds: int
    league_average: float | None
    league_rounds: int
    raw_gap: float | None
    expected_gap: float | None  # an estimate
    shared_players: float  # of the latest five, average over the rounds used as evidence
    evidence_age_days: float  # average, counted back from the newest match in the data
    warnings: tuple[str, ...]


def build_cards(matches: Sequence[Match], history: History, settings: Settings) -> list[Card]:
    """`matches` must be oldest first and already in `history`."""
    latest = {team: m for m in matches for team in m.rosters}
    today = _when(matches[-1])
    return [_card(key, latest[key.team_id], today, history, settings) for key in sorted(history.team)]


def _when(m: Match) -> datetime:
    return datetime.fromisoformat(m.started_at)


def _card(key: Key, latest: Match, today: datetime, history: History, settings: Settings) -> Card:
    past = history.past(key)
    evidence = [(m, m.tallies[key].rounds) for m in history.matches[key]]
    now = latest.rosters[key.team_id]
    shared = sum(n * len(now & m.rosters[key.team_id]) for m, n in evidence) / past.rounds
    age = sum(n * (today - _when(m)).days for m, n in evidence) / past.rounds
    warnings = (["roster has changed"] if shared <= ROSTER_CHANGED else []) + (
        ["evidence is old"] if age >= OLD_DAYS else [])
    if MEASURES[key.measure].verdict:
        j = judge(key, past, settings)
        verdict, reason, raw, gap = j.verdict, j.reason, j.raw_gap, j.expected_gap
    else:
        verdict = reason = gap = None
        raw = None if past.league is None else past.raw - past.league
    return Card(key.team_id, latest.names[key.team_id], key.map, key.side, key.measure, verdict, reason, past.raw,
                past.rounds, past.league, past.league_rounds, raw, gap, shared, age, tuple(warnings))
