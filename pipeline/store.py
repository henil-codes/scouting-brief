"""Reads and writes the clean files: one per match, a summary line and then one line per round."""
import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import orjson
import zstandard

from pipeline.clean import Cleaned
from pipeline.feed import read_lines
from pipeline.paths import clean_dir
from pipeline.schema import Round

SUFFIX = ".jsonl.zst"


@dataclass(frozen=True, slots=True)
class Summary:
    series_id: str
    rounds: int
    maps: int
    dropped: dict[str, int]
    score_mismatches: list[str]


def save(folder: Path, series_id: str, cleaned: Cleaned) -> Summary:
    rounds = cleaned.rounds
    summary = Summary(series_id, len(rounds), len({(r.session, r.game_id) for r in rounds}),
                      dict(cleaned.dropped), cleaned.score_mismatches)
    raw = b"\n".join(orjson.dumps(x) for x in (summary, *rounds))
    tmp = folder / f"{series_id}.tmp"
    tmp.write_bytes(zstandard.compress(raw))
    os.replace(tmp, folder / f"{series_id}{SUFFIX}")  # a crash never leaves half a file behind
    return summary


def read_summary(path: Path) -> Summary:
    return Summary(**orjson.loads(next(read_lines(path))))


def read_rounds(folder: Path | None = None) -> Iterator[Round]:
    """All clean rounds, match by match. Sort by `map_started_at` before any hold-out test."""
    for path in sorted((folder or clean_dir()).glob(f"*{SUFFIX}")):
        lines = read_lines(path)
        next(lines)
        for line in lines:
            yield Round.from_dict(orjson.loads(line))
