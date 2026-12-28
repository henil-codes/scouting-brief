"""One full run of the engine: choose on earlier matches, score on later ones, judge every team."""
from collections.abc import Sequence
from dataclasses import dataclass

from pipeline.engine.blend import choose_k
from pipeline.engine.cards import Card, build_cards
from pipeline.engine.evaluate import Comparison, Prediction, Score, compare, predictions, score
from pipeline.engine.history import History, split, walk
from pipeline.engine.measures import Match
from pipeline.engine.verdict import Settings, choose_settings, grouped


@dataclass(frozen=True, slots=True)
class Result:
    earlier_matches: int
    later_matches: int
    settings: Settings
    predictions: list[Prediction]
    scores: list[Score]
    comparison: Comparison | None
    cards: list[Card]


def run(matches: Sequence[Match]) -> Result:
    """`matches` must be oldest first."""
    earlier, later = split(matches)
    history = History()
    past_cases = walk(earlier, history)
    settings = choose_settings(past_cases)  # nothing after this line changes the settings
    ks = {g: choose_k(cs) for g, cs in grouped(past_cases).items()}
    next_cases = walk(later, history)
    return Result(
        len(earlier), len(later), settings,
        predictions([c for c in next_cases if (c.key.measure, c.key.side) in ks], ks),
        score(next_cases, settings), compare(next_cases, settings), build_cards(matches, history, settings))
