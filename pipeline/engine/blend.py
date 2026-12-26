"""The expected value next match: the team's own past mixed with the league average.

expected = (team total + K x league average) / (team rounds + K)

K acts like K extra rounds played at the league average. With few rounds of its own a team is
pulled strongly to the league, and with many rounds its own record takes over.
"""
from collections.abc import Callable, Sequence

from pipeline.engine.history import Case, Past

KS = (3, 5, 10, 20, 40, 80, 160, 320, 1000)

Guess = Callable[[Past], float]


def league_average(past: Past) -> float:
    if past.league is None:
        raise ValueError("no league average for this map and side")
    return past.league


def expected(past: Past, k: float) -> float:
    return (past.total + k * league_average(past)) / (past.rounds + k)


def round_error(cases: Sequence[Case], guess: Guess) -> float:
    """Squared error added up over every single round of the next matches."""
    total = 0.0
    for c in cases:
        q = guess(c.past)
        total += c.squares - 2 * q * c.rounds * c.mean + c.rounds * q * q
    return total


def gain(cases: Sequence[Case], guess: Guess) -> float:
    """Percent less error than guessing the league average. Below 0 is worse than the league."""
    return 100 * (1 - round_error(cases, guess) / round_error(cases, league_average))


def choose_k(cases: Sequence[Case]) -> int:
    return min(KS, key=lambda k: round_error(cases, lambda p: expected(p, k)))
