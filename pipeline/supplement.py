"""Exact cast positions from the ability supplement."""
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median

import orjson

from pipeline.feed import read_lines
from pipeline.schema import XYZ

# Normal matches have a movement sample about every 200 ms, low-rate ones every 1000 ms.
LOW_RATE_MS = 600


@dataclass(slots=True)
class Supplement:
    casts: dict[str, tuple[XYZ, XYZ]] = field(default_factory=dict)  # feed event id -> position, view
    low_rate_games: set[str] = field(default_factory=set)


def read_supplement(path: Path) -> Supplement:
    out = Supplement()
    if not path.exists():
        return out
    gaps: dict[str, list[int]] = {}
    for line in read_lines(path):
        x = orjson.loads(line)
        if x["quality"] != "ok":
            continue
        gaps.setdefault(x["game_id"], []).append(x["frame_after"]["offset_ms"] - x["frame_before"]["offset_ms"])
        if x["in_grid"] is True:
            p, v = x["interpolated"]["position"], x["interpolated"]["view"]
            out.casts[x["grid_event_id"]] = (p["x"], p["y"], p["z"]), (v["x"], v["y"], v["z"])
    out.low_rate_games = {game for game, g in gaps.items() if median(g) > LOW_RATE_MS}
    return out
