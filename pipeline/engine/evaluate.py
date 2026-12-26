"""Scores the chosen verdicts on later matches, which played no part in choosing them."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from pipeline.engine.blend import expected, gain
from pipeline.engine.history import Case
from pipeline.engine.verdict import (
    NOTICEABLE, Group, Luck, Settings, Verdict, grouped, judge, next_gap, raw_gap, repeated, share)

VERDICTS: tuple[Verdict, ...] = ("Prepare", "Watch", "Ignore", "Not enough data")
RESAMPLES = 1000


@dataclass(frozen=True, slots=True)
class Prediction:
    """Percent less error on single rounds than guessing the league average."""
    measure: str
    side: str
    k: int
    raw: float
    blended: float
    rounds: int
    cases: int


@dataclass(frozen=True, slots=True)
class Score:
    measure: str
    side: str
    verdict: Verdict
    cases: int
    repeated: float
    likely_range: tuple[float, float]  # 95%, from resampling whole matches
    by_luck: float
    # Average sizes. The next gap counts as negative when the habit reversed.
    raw_gap: float
    expected_gap: float | None
    next_gap: float


def predictions(cases: Sequence[Case], ks: Mapping[Group, int]) -> list[Prediction]:
    return [Prediction(*g, ks[g], gain(cs, lambda p: p.raw), gain(cs, lambda p: expected(p, ks[g])),
                       sum(c.rounds for c in cs), len(cs)) for g, cs in grouped(cases).items()]


def score(cases: Sequence[Case], settings: Settings) -> list[Score]:
    out = []
    for g, cs in grouped([c for c in cases if (c.key.measure, c.key.side) in settings.groups]).items():
        luck = Luck.of(cs)
        judged = [(judge(c.key, c.past, settings), c) for c in cs]
        for v in VERDICTS:
            rows = [(j, c) for j, c in judged if j.verdict == v]
            if not rows:
                continue
            picked = [c for _, c in rows]
            hits = [repeated(c) for c in picked]
            gaps = [abs(j.expected_gap) for j, _ in rows if j.expected_gap is not None]
            out.append(Score(
                *g, v, len(rows), sum(hits) / len(hits), _range(picked, hits), luck.rate(picked),
                float(np.mean([abs(raw_gap(c)) for c in picked])), float(np.mean(gaps)) if gaps else None,
                float(np.mean([next_gap(c) if raw_gap(c) > 0 else -next_gap(c) for c in picked]))))
    return out


@dataclass(frozen=True, slots=True)
class Comparison:
    """Prepare against believing every noticeable raw gap, whatever its sample size."""
    prepare_cases: int
    prepare_repeated: float
    any_gap_cases: int
    any_gap_repeated: float


def compare(cases: Sequence[Case], settings: Settings) -> Comparison | None:
    cs = [c for c in cases if (c.key.measure, c.key.side) in settings.groups]
    prepare = [repeated(c) for c in cs if judge(c.key, c.past, settings).verdict == "Prepare"]
    any_gap = [repeated(c) for c in cs if abs(raw_gap(c)) >= NOTICEABLE[c.key.measure]]
    if not prepare or not any_gap:
        return None
    return Comparison(len(prepare), share(prepare), len(any_gap), share(any_gap))


def _range(cases: Sequence[Case], hits: Sequence[bool]) -> tuple[float, float]:
    """Resamples whole matches, because the cases inside one match are related."""
    ids = {s: i for i, s in enumerate(sorted({c.series_id for c in cases}))}
    match = np.array([ids[c.series_id] for c in cases])
    n, k = np.bincount(match, minlength=len(ids)), np.bincount(match, hits, len(ids))
    draws = np.random.default_rng(0).multinomial(len(ids), np.ones(len(ids)) / len(ids), RESAMPLES)
    lo, hi = np.percentile((draws @ k) / (draws @ n), [2.5, 97.5])
    return float(lo), float(hi)
