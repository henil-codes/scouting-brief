"""Choose the verdict cut-offs on earlier matches, score them on later ones, and judge every team.

python -m pipeline.engine     needs the clean rounds from `python -m pipeline`

Writes settings.json, proof.json and tendencies.json to .data/engine/.
"""
import os
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import orjson

from pipeline.engine.blend import choose_k
from pipeline.engine.cards import Card, build_cards
from pipeline.engine.evaluate import VERDICTS, Prediction, Score, compare, predictions, score
from pipeline.engine.history import History, split, walk
from pipeline.engine.measures import MEASURES, by_match
from pipeline.engine.verdict import NOTICEABLE, Group, Settings, choose_settings, grouped
from pipeline.paths import clean_dir
from pipeline.store import read_rounds

# docs/FINDINGS.md, "The engine": K, raw gain, blended gain, rounds in the later half.
FINDINGS: dict[Group, tuple[int, float, float, int]] = {
    ("operator", "attack"): (20, 3.3, 7.7, 11_994),
    ("operator", "defence"): (20, -5.3, 2.3, 11_313),
    ("early_abilities", "attack"): (20, -0.7, 2.4, 16_467),
    ("early_abilities", "defence"): (20, -2.1, 1.6, 16_445),
    ("first_kill_time", "attack"): (40, -3.4, 0.3, 16_459),
    ("first_kill_time", "defence"): (40, -3.0, 0.6, 16_439),
    ("plant_time", "attack"): (20, -6.6, 0.4, 11_413),
}


def main() -> int:
    matches = by_match(read_rounds())
    if len(matches) < 2:
        raise SystemExit(f"No clean rounds in {clean_dir()}. Run `python -m pipeline` first.")
    earlier, later = split(matches)
    history = History()
    past_cases = walk(earlier, history)
    settings = choose_settings(past_cases)  # nothing after this line changes the settings
    ks = {g: choose_k(cs) for g, cs in grouped(past_cases).items()}
    next_cases = walk(later, history)
    found = predictions([c for c in next_cases if (c.key.measure, c.key.side) in ks], ks)
    scores = score(next_cases, settings)
    cards = build_cards(matches, history, settings)

    same = print_predictions(found)
    print_settings(settings, len(earlier))
    print_scores(scores, len(later))
    comparison = compare(next_cases, settings)
    if comparison:
        print(f"   Prepare, all measures: {comparison.prepare_repeated:.1%} of {comparison.prepare_cases:,}. Believing "
              f"every noticeable raw gap: {comparison.any_gap_repeated:.1%} of {comparison.any_gap_cases:,}")
    print_cards(cards)
    out = clean_dir().parent / "engine"
    out.mkdir(parents=True, exist_ok=True)
    _save(out / "settings.json", {
        "min_rounds": settings.min_rounds, "noticeable": NOTICEABLE,
        "groups": [{"measure": m, "side": s, "cutoffs": c} for (m, s), c in settings.groups.items()]})
    _save(out / "proof.json", {"earlier_matches": len(earlier), "later_matches": len(later),
                               "predictions": found, "verdicts": scores, "comparison": comparison})
    _save(out / "tendencies.json", cards)
    print(f"\nWrote settings.json, proof.json and tendencies.json to {out}")
    return 0 if same else 1


def _save(path: Path, value: Any) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(orjson.dumps(value))
    os.replace(tmp, path)


def _name(measure: str, side: str) -> str:
    return f"{MEASURES[measure].label}, {side}"


def _gap(measure: str, value: float | None) -> str:
    if value is None:
        return "-"
    return f"{100 * value:.0f} pts" if measure == "operator" else f"{value:.2f}"


def print_predictions(found: Sequence[Prediction]) -> bool:
    print("1. Guessing the next match: error saved against the league average (+ is better)")
    print(f"   {'':44s}{'K':>4s}{'raw past':>10s}{'blended':>9s}{'rounds':>9s}  docs/FINDINGS.md")
    ok = {(p.measure, p.side) for p in found} == set(FINDINGS)
    for p in found:
        got = p.k, round(p.raw, 1), round(p.blended, 1), p.rounds
        same = FINDINGS.get((p.measure, p.side)) == got
        ok = ok and same
        print(f"   {_name(p.measure, p.side):44s}{p.k:4d}{p.raw:+9.1f}%{p.blended:+8.1f}%{p.rounds:9,}  "
              f"{'same' if same else 'DIFFERENT'}")
    return ok


def print_settings(s: Settings, matches: int) -> None:
    print(f"\n2. Cut-offs chosen on the earlier {matches} matches")
    print(f"   Not enough data: fewer than {s.min_rounds} rounds")
    for (m, side), c in s.groups.items():
        prepare = "never reached" if c.prepare is None else f"from {_gap(m, c.prepare)}"
        fades = f" or expected gap under {_gap(m, c.ignore)}" if c.ignore else ""
        print(f"   {_name(m, side):44s} Prepare: expected gap {prepare}. "
              f"Ignore: raw gap under {_gap(m, NOTICEABLE[m])}{fades}")


def print_scores(scores: Sequence[Score], matches: int) -> None:
    print(f"\n3. Verdicts scored on the later {matches} matches. "
          "Repeated: same side of the league average again next match")
    print(f"   {'':44s}{'':17s}{'cases':>6s}{'repeated':>10s}{'range':>9s}{'by luck':>9s}"
          f"{'raw gap':>9s}{'expected':>10s}{'next gap':>10s}")
    for s in scores:
        lo, hi = s.likely_range
        print(f"   {_name(s.measure, s.side):44s}{s.verdict:17s}{s.cases:6,}{s.repeated:10.0%}"
              f"{f'{100 * lo:.0f}-{100 * hi:.0f}%':>9s}{s.by_luck:9.0%}{_gap(s.measure, s.raw_gap):>9s}"
              f"{_gap(s.measure, s.expected_gap):>10s}{_gap(s.measure, s.next_gap):>10s}")


def print_cards(cards: Sequence[Card]) -> None:
    counts = Counter(c.verdict for c in cards if c.verdict)
    print(f"\n4. All teams today: {sum(counts.values()):,} possible habits (team, map, side and measure)")
    for v in VERDICTS:
        warned = sum(1 for c in cards if c.verdict == v and c.warnings)
        print(f"   {v:17s}{counts[v]:6,}   {warned:,} with a roster or age warning")


if __name__ == "__main__":
    raise SystemExit(main())
