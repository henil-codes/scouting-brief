"""Puts the engine's result and the collected totals together, and writes the files."""
import os
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

import orjson

from pipeline.engine.cards import Card
from pipeline.engine.measures import MEASURES, Key, Match, by_match
from pipeline.engine.run import Result, run
from pipeline.engine.verdict import NOTICEABLE, PREPARE_TARGET
from pipeline.export.collect import CELL_CM, Collector, pick
from pipeline.export.schema import (
    CutoffRow, Example, Index, MapRounds, MapTotals, Proof, ReviewRound, TeamEntry, TeamFile, Tendency)
from pipeline.schema import Round

DECIMALS = 4


def build(rounds: Iterable[Round], *, synthetic: bool) -> dict[str, Any]:
    """Every file the app needs, by its path."""
    collector = Collector()
    matches = by_match(collector.watch(rounds))
    if len(matches) < 2:
        raise SystemExit("No clean rounds found. Run `python -m pipeline` first.")
    result = run(matches)
    leagues = collector.league_maps()
    teams = _teams(matches, result.cards, collector)
    index = Index(
        synthetic, _day(matches[-1]), CELL_CM // 100, tuple(MEASURES.values()), _map_rounds(leagues, both_teams=True),
        tuple(TeamEntry(t.id, t.name, t.newest_match, _map_rounds(t.maps)) for t in teams),
        _example(teams))
    return {"index.json": index, "proof.json": _proof(result),
            **{f"maps/{m.map}.json": m for m in leagues}, **{f"teams/{t.id}.json": t for t in teams}}


def _day(m: Match) -> str:
    return m.started_at[:10]


def _map_rounds(maps: Sequence[MapTotals], both_teams: bool = False) -> tuple[MapRounds, ...]:
    # Each round is one team's attack and the other's defence, so the league would count it twice.
    return tuple(MapRounds(m.map, m.attack.rounds if both_teams else m.attack.rounds + m.defence.rounds) for m in maps)


def _teams(matches: Sequence[Match], cards: Sequence[Card], collector: Collector) -> list[TeamFile]:
    latest = {team: m for m in matches for team in m.rosters}
    by_team: dict[str, list[Tendency]] = {team: [] for team in latest}
    for c in cards:
        by_team[c.team_id].append(_tendency(c, collector))
    files = [TeamFile(team, m.names[team], _day(m), tuple(by_team[team]), collector.team_maps(team))
             for team, m in latest.items()]
    return sorted(files, key=lambda t: (t.name.lower(), t.id))


def _example(teams: Sequence[TeamFile]) -> Example | None:
    """An opponent and map for first-time visitors: something to prepare for next to a large gap that is expected to fade.

    Both on one measure would confuse, because the two sides have different cut-offs. Warnings and
    missing verdicts would distract. Among the rest, the largest fading gap wins.
    """
    found: list[tuple[float, str, str]] = []
    for team in teams:
        for map in {t.map for t in team.tendencies}:
            cards = [t for t in team.tendencies if t.map == map and t.verdict is not None]
            fading = [t for t in cards if t.reason == "expected to fade"]
            prepare = {t.measure for t in cards if t.verdict == "Prepare"}
            if (not fading or not prepare or prepare & {t.measure for t in fading}
                    or any(t.warnings or t.verdict == "Not enough data" for t in cards)):
                continue
            size = max(abs(t.raw_gap or 0) / NOTICEABLE[t.measure] for t in fading)
            found.append((-size, team.id, map))
    return Example(*min(found)[1:]) if found else None


def _tendency(c: Card, collector: Collector) -> Tendency:
    matching: int | None = None
    review: tuple[ReviewRound, ...] = ()
    # Without a noticeable gap there is no habit to show examples of.
    if (c.expected_gap is not None and c.raw_gap is not None and c.league_average is not None
            and abs(c.raw_gap) >= NOTICEABLE[c.measure]):
        found = collector.matching(Key(c.team_id, c.map, c.side, c.measure), c.league_average, c.raw_gap > 0)
        matching, review = len(found), pick(found)
    return Tendency(c.map, c.side, c.measure, c.verdict, c.reason, c.team_average, c.team_rounds, c.league_average,
                    c.league_rounds, c.raw_gap, c.expected_gap, c.shared_players, c.evidence_age_days, c.warnings,
                    matching, review)


def _proof(r: Result) -> Proof:
    return Proof(
        r.earlier_matches, r.later_matches, r.settings.min_rounds, PREPARE_TARGET,
        tuple(CutoffRow(m, s, c.k, NOTICEABLE[m], c.prepare, c.ignore) for (m, s), c in r.settings.groups.items()),
        tuple(r.predictions), tuple(r.scores), r.comparison)


def _rounded(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, DECIMALS)
    if isinstance(value, dict):
        return {k: _rounded(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_rounded(v) for v in value]
    return value


def write(folder: Path, files: Mapping[str, Any]) -> int:
    """Replaces the files of an earlier export. Returns the total size in bytes."""
    for old in ("maps", "teams"):
        (folder / old).mkdir(parents=True, exist_ok=True)
        for path in (folder / old).glob("*.json"):
            path.unlink()
    size = 0
    for name, value in files.items():
        path = folder / name
        raw = orjson.dumps(_rounded(asdict(value)), option=orjson.OPT_APPEND_NEWLINE)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(raw)
        os.replace(tmp, path)
        size += len(raw)
    return size
