"""Prepare, Watch, Ignore or Not enough data, and how the cut-offs are chosen.

Four targets below are product judgements. Everything else is worked out from earlier matches:
K, the minimum number of rounds, and the Prepare and Ignore cut-offs.
"""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from pipeline.engine.blend import choose_k, expected, gain
from pipeline.engine.history import Case, Past
from pipeline.engine.measures import EARLY_ABILITIES, MEASURES, OPERATOR, Key

Verdict = Literal["Prepare", "Watch", "Ignore", "Not enough data"]
Reason = Literal["few league rounds", "few team rounds", "close to the league average", "expected to fade",
                 "uncertain", "likely to repeat"]
Group = tuple[str, str]  # measure id, side

# Judgements, not statistics.
NOTICEABLE = {OPERATOR.id: 0.10, EARLY_ABILITIES.id: 0.5}  # smallest raw gap worth a coach's time
PREPARE_TARGET = 0.75  # Prepare should repeat in at least 3 of 4 next matches
LUCK_MARGIN = 0.10  # Ignore repeats at most this much more often than luck alone
MIN_CASES = 30  # never set a cut-off on fewer cases than this

STEP = {OPERATOR.id: 0.01, EARLY_ABILITIES.id: 0.05}
STEPS = 60
ROUND_BANDS = (1, 5, 10, 15, 20, 30, 60)


@dataclass(frozen=True, slots=True)
class Cutoffs:
    k: int
    prepare: float | None  # smallest expected gap for Prepare; None if no gap was reliable enough
    ignore: float  # expected gaps below this are Ignore


@dataclass(frozen=True, slots=True)
class Settings:
    min_rounds: int
    groups: Mapping[Group, Cutoffs]


@dataclass(frozen=True, slots=True)
class Judgement:
    verdict: Verdict
    reason: Reason
    raw_gap: float | None
    expected_gap: float | None  # None when there is not enough data, so it is never shown


def judge(key: Key, past: Past, settings: Settings) -> Judgement:
    if not MEASURES[key.measure].verdict:
        raise ValueError(f"{key.measure} is context only and gets no verdict")
    if past.league is None:
        return Judgement("Not enough data", "few league rounds", None, None)
    raw = past.raw - past.league if past.rounds else None
    if raw is None or past.rounds < settings.min_rounds:
        return Judgement("Not enough data", "few team rounds", raw, None)
    cut = settings.groups[key.measure, key.side]
    gap = expected(past, cut.k) - past.league
    if abs(raw) < NOTICEABLE[key.measure]:
        return Judgement("Ignore", "close to the league average", raw, gap)
    if abs(gap) < cut.ignore:
        return Judgement("Ignore", "expected to fade", raw, gap)
    if cut.prepare is not None and abs(gap) >= cut.prepare:
        return Judgement("Prepare", "likely to repeat", raw, gap)
    return Judgement("Watch", "uncertain", raw, gap)


def raw_gap(c: Case) -> float:
    assert c.past.league is not None
    return c.past.raw - c.past.league


def next_gap(c: Case) -> float:
    assert c.past.league is not None
    return c.mean - c.past.league


def repeated(c: Case) -> bool:
    """The team was on the same side of the league average again in its next match."""
    return raw_gap(c) * next_gap(c) > 0


def share(flags: Sequence[bool]) -> float:
    return sum(flags) / len(flags)


@dataclass(frozen=True, slots=True)
class Luck:
    """How often any team lands above or below the league average in one match.

    This is not always half: most teams never hold an attacking Operator in a given match, so
    "below average" comes true for almost everyone.
    """
    above: float
    below: float

    @classmethod
    def of(cls, cases: Sequence[Case]) -> "Luck":
        return cls(share([next_gap(c) > 0 for c in cases]), share([next_gap(c) < 0 for c in cases]))

    def rate(self, cases: Sequence[Case]) -> float:
        """The repeat rate luck alone would give these cases."""
        return sum(self.above if raw_gap(c) > 0 else self.below for c in cases) / len(cases)


def grouped(cases: Sequence[Case]) -> dict[Group, list[Case]]:
    out: dict[Group, list[Case]] = {}
    for c in cases:
        out.setdefault((c.key.measure, c.key.side), []).append(c)
    return dict(sorted(out.items()))


def raw_gain_by_rounds(groups: Mapping[Group, Sequence[Case]]) -> dict[int, float]:
    """How a team's own past compares with the league average as a guess, by rounds of evidence.

    Averaged over the groups. Below 0 means the league average is the better guess.
    """
    out = {}
    for lo, hi in zip(ROUND_BANDS, (*ROUND_BANDS[1:], float("inf"))):
        bands = [[c for c in cases if lo <= c.past.rounds < hi] for cases in groups.values()]
        gains = [gain(b, lambda p: p.raw) for b in bands if len(b) >= MIN_CASES]
        if gains:
            out[lo] = sum(gains) / len(gains)
    return out


def choose_min_rounds(groups: Mapping[Group, Sequence[Case]]) -> int:
    """The fewest rounds from which a team's own record is at least as good a guess as the league's."""
    gains = raw_gain_by_rounds(groups)
    good = [lo for lo in gains if all(g >= 0 for band, g in gains.items() if band >= lo)]
    if not good:
        raise ValueError("a team's own record never beat the league average, so no minimum can be chosen")
    return min(good)


def choose_cutoffs(measure: str, cases: Sequence[Case], min_rounds: int) -> Cutoffs:
    k = choose_k(cases)
    luck = Luck.of(cases)
    usable = [(abs(expected(c.past, k) - c.past.league), c) for c in cases
              if c.past.rounds >= min_rounds and abs(raw_gap(c)) >= NOTICEABLE[measure]]
    prepare, ignore = None, 0.0
    for i in range(1, STEPS + 1):
        cut = round(i * STEP[measure], 4)
        above = [c for gap, c in usable if gap >= cut]
        below = [c for gap, c in usable if gap < cut]
        if prepare is None and len(above) >= MIN_CASES and share([repeated(c) for c in above]) >= PREPARE_TARGET:
            prepare = cut
        if len(below) >= MIN_CASES and share([repeated(c) for c in below]) <= luck.rate(below) + LUCK_MARGIN:
            ignore = cut
    return Cutoffs(k, prepare, ignore if prepare is None else min(ignore, prepare))


def choose_settings(cases: Sequence[Case]) -> Settings:
    """Pass earlier matches only."""
    groups = grouped([c for c in cases if MEASURES[c.key.measure].verdict])
    minimum = choose_min_rounds(groups)
    return Settings(minimum, {g: choose_cutoffs(g[0], cs, minimum) for g, cs in groups.items()})
