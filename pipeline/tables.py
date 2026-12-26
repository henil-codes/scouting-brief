"""The starter repo's lookup tables, keyed by id."""
import csv
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class GameInfo:
    map: str
    patch: str
    started_at: str
    valid: bool
    score: dict[str, int]  # official rounds won, by team id


@dataclass(frozen=True, slots=True)
class Tables:
    events: dict[str, str]  # series id -> event name
    games: dict[tuple[str, int, str], GameInfo]  # series, session, game
    active: frozenset[tuple[str, str, str]]  # series, game, player


def _rows(path: Path) -> Iterator[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as f:
        # The meta tables cover two games. val/series.csv has no title column.
        yield from (r for r in csv.DictReader(f) if r.get("title", "val") == "val")


def read_tables(data: Path) -> Tables:
    return Tables(
        events={r["series_id"]: r["event"] for r in _rows(data / "val" / "series.csv")},
        games={
            (r["series_id"], int(r["session"]), r["game_id"]): GameInfo(
                r["map"], r["patch"], r["started_at"], r["session_valid"] == "True",
                {r["team1_id"]: int(r["team1_score"]), r["team2_id"]: int(r["team2_score"])})
            for r in _rows(data / "meta" / "games.csv")},
        active=frozenset(
            (r["series_id"], r["game_id"], r["player_id"])
            for r in _rows(data / "meta" / "rosters.csv") if r["participation_status"] == "active"),
    )
