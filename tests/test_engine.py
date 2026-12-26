"""The tendency engine, on made-up rounds only. Synthetic: no real teams, players or data."""
import random
from dataclasses import replace

import orjson
import pytest

from pipeline.clean import Cleaned
from pipeline.engine import __main__ as command
from pipeline.engine.blend import choose_k, expected, gain
from pipeline.engine.cards import build_cards
from pipeline.engine.evaluate import compare, score
from pipeline.engine.history import MIN_LEAGUE_ROUNDS, Case, History, Past, split, walk
from pipeline.engine.measures import Key, by_match, observe
from pipeline.engine.verdict import (
    MIN_CASES, PREPARE_TARGET, Cutoffs, Luck, Settings, choose_cutoffs, choose_min_rounds, choose_settings, grouped,
    judge, repeated, share)
from pipeline.schema import Cast, Kill, Plant, Player, Round, Team
from pipeline.store import save

OP, EARLY = "operator", "early_abilities"
OP_DEFENCE = Key("t1", "fakemap", "defence", OP)
SETTINGS = Settings(20, {(m, s): Cutoffs(20, 0.12 if m == OP else 0.55, 0.05 if m == OP else 0.4)
                         for m in (OP, EARLY) for s in ("attack", "defence")})


def make_round(series="1", attacker="t1", defender="t2", number=2, day=1, *, operators=(), loadout=4000, pistol=False,
               casts=(), kills=(), plant=None, roster="", map="fakemap"):
    players = tuple(
        Player(f"{t}{roster}p{i}", "Same Name", t, "fake-agent", loadout, 0, 50,
               ("operator",) if t in operators and i == 0 else ("fake-rifle",), {}, None, None)
        for t in (attacker, defender) for i in range(5))
    when = f"{2025 + day // 336}-{day % 336 // 28 + 1:02d}-{day % 28 + 1:02d}T00:00:00Z"
    return Round(
        series, f"game-{series}", 1, "Synthetic Cup", map, "0.1", when, when, number, number, pistol, False, False,
        Team(attacker, f"Synthetic {attacker}", 0), Team(defender, f"Synthetic {defender}", 0), players,
        attacker, "madeUpWin", 60.0, tuple(kills), tuple(casts), plant, None, None)


def kill(t, killer, victim, kind="kill"):
    return Kill(t, kind, killer, victim, None, None, None)


def cast(t, player):
    return Cast(t, player, "fake-smoke", None, None, None)


def values(r, measure):
    return {(k.team_id, k.side): v for k, v in observe(r) if k.measure == measure}


def past(rate, rounds, league=0.3):
    return Past(league, 1000, rounds, rate * rounds)


def case(rate, rounds, mean, *, key=OP_DEFENCE, league=0.3, n=10, series="s"):
    return Case(key, series, past(rate, rounds, league), n, mean, n * mean)


# --- Measures ---

def test_operator_counts_only_full_buys_after_the_pistol():
    assert values(make_round(operators=["t2"]), OP) == {("t1", "attack"): 0.0, ("t2", "defence"): 1.0}
    assert values(make_round(operators=["t2"], loadout=3599), OP) == {}
    assert values(make_round(operators=["t2"], pistol=True), OP) == {}


def test_early_abilities_counts_the_first_20_seconds_of_each_team():
    casts = [cast(-1, "t1p0"), cast(0, "t1p0"), cast(20, "t1p1"), cast(20.1, "t1p1"), cast(5, "t2p0"), cast(5, "bench")]
    assert values(make_round(casts=casts), EARLY) == {("t1", "attack"): 2.0, ("t2", "defence"): 1.0}


def test_first_kill_ignores_teamkills_and_people_who_are_not_playing():
    kills = [kill(3, "t1p0", "t1p1", "teamkill"), kill(4, "bench", "t1p1"), kill(30, "t1p0", "t2p0"),
             kill(9, "t2p0", "t1p2")]
    assert values(make_round(kills=kills), "first_kill_time") == {("t1", "attack"): 9, ("t2", "defence"): 9}
    assert values(make_round(), "first_kill_time") == {}


def test_plant_time_needs_a_plant_credited_to_a_player():
    assert values(make_round(plant=Plant(40, "t1p0", None, False)), "plant_time") == {("t1", "attack"): 40}
    assert values(make_round(plant=Plant(40, None, None, False)), "plant_time") == {}


def test_matches_are_ordered_by_date_not_by_id():
    assert [m.series_id for m in by_match([make_round("1", day=9), make_round("2", day=3)])] == ["2", "1"]


# --- Only earlier matches ---

def league(matches=240, teams=12, seed=0, consistent=True):
    """A made-up league. If `consistent`, each team has its own steady habits; otherwise all teams are alike."""
    rng = random.Random(seed)
    names = [f"t{i}" for i in range(teams)]
    # Half the teams nearly always hold an Operator and use many abilities; the others rarely do.
    habit = {t: (0.9 if i % 2 else 0.1) if consistent else 0.5 for i, t in enumerate(names)}
    rounds = []
    for s in range(matches):
        a, b = rng.sample(names, 2)
        for n in range(20):
            sides = (a, b) if n < 10 else (b, a)
            rounds.append(make_round(
                str(s), *sides, number=n + 2, day=s,
                operators=[t for t in sides if rng.random() < habit[t]],
                casts=[cast(5, f"{t}p{i}") for t in sides for i in range(5) if rng.random() < habit[t]]))
    return rounds


@pytest.fixture(scope="module")
def steady():
    return league()


def test_a_case_sees_only_matches_before_it():
    rounds = [make_round(str(s), day=s, number=n, operators=["t1"] if s < 2 else [])
              for s in range(3) for n in range(MIN_LEAGUE_ROUNDS)]
    cases = [c for c in walk(by_match(rounds), History()) if c.key == Key("t1", "fakemap", "attack", OP)]
    assert [(c.past.rounds, c.past.total, c.past.league, c.mean) for c in cases] == [
        (100, 100, 1.0, 1.0), (200, 200, 1.0, 0.0)]


def test_changing_later_matches_does_not_change_the_settings(steady):
    def settings(rounds):
        return choose_settings(walk(split(by_match(rounds))[0], History()))

    changed = [r if int(r.series_id) < 120 else replace(r, casts=(), players=tuple(
        replace(p, items=("operator",)) for p in r.players)) for r in steady]
    assert settings(steady) == settings(changed)


def test_no_case_until_the_league_average_is_known():
    rounds = [make_round(str(s), day=s, number=n) for s in range(2) for n in range(MIN_LEAGUE_ROUNDS - 1)]
    assert walk(by_match(rounds), History()) == []


# --- Blend ---

def test_expected_rate_follows_the_formula_in_the_plan():
    assert expected(past(0.9, 10), 20) == pytest.approx((9 + 20 * 0.3) / 30)


@pytest.mark.parametrize("rate", [0.0, 0.2, 0.5, 1.0])
def test_expected_gap_is_always_smaller_and_on_the_same_side(rate):
    small, large = (expected(past(rate, n), 20) - 0.3 for n in (5, 50))
    assert 0 < small / (rate - 0.3) < large / (rate - 0.3) < 1


def test_k_is_small_for_steady_habits_and_large_for_noise():
    steady = [case(r, 20, r) for r in (0.0, 0.6)]
    noise = [case(r, 20, 0.3) for r in (0.0, 0.6)]
    assert choose_k(steady) == 3
    assert choose_k(noise) == 1000


def test_gain_is_measured_against_the_league_average():
    cases = [case(0.6, 20, 0.6), case(0.0, 20, 0.0)]
    assert gain(cases, lambda p: p.league) == pytest.approx(0)
    assert gain(cases, lambda p: p.raw) > 0
    assert gain([case(0.6, 20, 0.0)], lambda p: p.raw) < 0


# --- Verdicts ---

@pytest.mark.parametrize("known, verdict, reason", [
    (past(0.9, 20), "Prepare", "likely to repeat"),
    (past(0.0, 40), "Prepare", "likely to repeat"),  # below the league counts too
    (past(0.45, 20), "Watch", "uncertain"),
    (past(0.399, 200), "Ignore", "close to the league average"),
    (past(0.9, 19), "Not enough data", "few team rounds"),
    (Past(0.3, 1000, 0, 0.0), "Not enough data", "few team rounds"),
    (Past(None, 65, 65, 60.0), "Not enough data", "few league rounds"),
])
def test_verdicts(known, verdict, reason):
    j = judge(OP_DEFENCE, known, SETTINGS)
    assert (j.verdict, j.reason) == (verdict, reason)
    assert (j.expected_gap is None) == (verdict == "Not enough data")


def test_a_noticeable_gap_that_should_shrink_away_is_ignored():
    j = judge(Key("t1", "fakemap", "attack", EARLY), Past(5.0, 1000, 20, 20 * 5.7), SETTINGS)
    assert (j.verdict, j.reason) == ("Ignore", "expected to fade")
    assert j.raw_gap == pytest.approx(0.7)
    assert j.expected_gap == pytest.approx(0.35)


@pytest.mark.parametrize("measure", ["first_kill_time", "plant_time"])
def test_timing_never_gets_a_verdict(measure):
    with pytest.raises(ValueError, match="context only"):
        judge(Key("t1", "fakemap", "attack", measure), past(0.9, 50), SETTINGS)


def test_prepare_is_impossible_when_no_cutoff_was_reliable():
    settings = Settings(20, {(OP, "defence"): Cutoffs(20, None, 0.0)})
    assert judge(OP_DEFENCE, past(1.0, 500), settings).verdict == "Watch"


# --- Choosing the cut-offs ---

def test_luck_is_not_always_half():
    # Nine teams in ten never do it, so "below average" comes true almost every time.
    cases = [case(0.0, 20, 0.0)] * 9 + [case(0.6, 20, 1.0)]
    luck = Luck.of(cases)
    assert (luck.above, luck.below) == (0.1, 0.9)
    assert luck.rate(cases) == pytest.approx(0.9 * 0.9 + 0.1 * 0.1)


def test_prepare_cutoff_is_the_smallest_gap_that_meets_the_target():
    # Expected gaps are half the raw gaps here: 0.30 repeats always, 0.20 in 3 of 5, 0.10 never.
    cases = [case(0.9, 20, 0.5)] * 50 + [case(0.7, 20, m) for m in (0.5, 0.5, 0.5, 0.1, 0.1)] * 10 + [
        case(0.5, 20, 0.1)] * 50
    found = choose_cutoffs(OP, cases, 20)
    limit = min(abs(expected(c.past, found.k) - 0.3) for c in cases if c.past.raw == 0.7)
    assert found.prepare is not None and 0 < found.prepare <= limit
    above = [c for c in cases if abs(expected(c.past, found.k) - 0.3) >= found.prepare]
    assert share([repeated(c) for c in above]) == 0.8 >= PREPARE_TARGET


def test_no_prepare_cutoff_from_too_few_cases():
    assert choose_cutoffs(OP, [case(0.9, 20, 0.5)] * (MIN_CASES - 1), 20).prepare is None
    assert choose_cutoffs(OP, [case(0.9, 20, 0.5)] * MIN_CASES, 20).prepare is not None


def test_minimum_rounds_is_where_a_teams_own_record_stops_misleading():
    # Up to 14 rounds the past is wrong, from 15 it is right.
    cases = [case(r, n, r if n >= 15 else 0.6 - r) for n in (3, 7, 12, 15, 25, 45, 80) for r in (0.0, 0.6)
             for _ in range(MIN_CASES)]
    assert choose_min_rounds(grouped(cases)) == 15


def test_one_lucky_group_of_small_samples_does_not_lower_the_minimum():
    # The past happens to be right at 5-9 rounds, wrong at 10-14, then right for good.
    cases = [case(r, n, r if n == 7 or n >= 15 else 0.6 - r) for n in (3, 7, 12, 15, 25, 45, 80) for r in (0.0, 0.6)
             for _ in range(MIN_CASES)]
    assert choose_min_rounds(grouped(cases)) == 15


def test_gaps_that_repeat_no_more_than_luck_are_ignored():
    # The larger gap always repeats. The smaller one repeats half the time, which is what luck gives.
    big = [case(0.9, 20, 0.5), case(0.0, 20, 0.1)] * 50
    small = [case(0.45, 20, m) for m in (0.5, 0.1)] * 150
    found = choose_cutoffs(OP, big + small, 20)
    gaps = {c.past.raw: abs(expected(c.past, found.k) - 0.3) for c in big + small}
    assert gaps[0.45] < found.ignore <= gaps[0.0]


def test_no_prepare_when_teams_do_not_differ():
    cases = grouped(walk(by_match(league(consistent=False)), History()))
    assert {choose_cutoffs(m, cs, 20).prepare for (m, _), cs in cases.items() if m in (OP, EARLY)} == {None}


def test_steady_habits_are_found_and_hold_up_later(steady):
    earlier, later = split(by_match(steady))
    history = History()
    settings = choose_settings(walk(earlier, history))
    prepare = [s for s in score(walk(later, history), settings) if s.verdict == "Prepare"]
    assert len(prepare) == 4
    for s in prepare:
        assert s.repeated > 0.95
        assert s.likely_range[0] <= s.repeated <= s.likely_range[1]
        assert 0.3 < s.by_luck < 0.7


def test_comparison_counts_small_samples_only_for_the_unfiltered_rule():
    cases = [case(0.9, 30, 0.5)] * 3 + [case(0.9, 5, 0.1)] + [case(0.31, 30, 0.5)]
    c = compare(cases, SETTINGS)
    assert (c.prepare_cases, c.prepare_repeated, c.any_gap_cases, c.any_gap_repeated) == (3, 1.0, 4, 0.75)


# --- Cards and the command ---

def cards_for(rounds):
    matches = by_match(rounds)
    history = History()
    walk(matches, history)
    return {(c.team_id, c.side, c.measure): c for c in build_cards(matches, history, SETTINGS)}


def test_cards_warn_about_a_new_roster_and_old_evidence():
    old = [make_round("1", day=1, number=n, plant=Plant(30, "t1p0", None, False)) for n in range(100)]
    new = [make_round("2", "t1", "t3", day=300, number=1, roster="new")]
    cards = cards_for(old + new)
    first = cards["t1", "attack", EARLY]
    assert first.warnings == ("roster has changed", "evidence is old")
    assert first.team_rounds == 101
    assert first.shared_players == pytest.approx(5 / 101)
    assert cards["t3", "defence", EARLY].warnings == ()


def test_timing_cards_have_context_but_no_verdict():
    card = cards_for([make_round(number=n, plant=Plant(30, "t1p0", None, False)) for n in range(100)])[
        "t1", "attack", "plant_time"]
    assert (card.verdict, card.reason, card.expected_gap) == (None, None, None)
    assert (card.team_average, card.team_rounds) == (30, 100)


def test_command_writes_the_files_and_reports_a_mismatch(steady, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SCOUT_LOCAL_DIR", str(tmp_path))
    (tmp_path / "clean").mkdir()
    by_series = {}
    for r in steady:
        by_series.setdefault(r.series_id, []).append(r)
    for series, rounds in by_series.items():
        save(tmp_path / "clean", series, Cleaned(rounds))
    assert command.main() == 1  # made-up data cannot match docs/FINDINGS.md
    assert "DIFFERENT" in capsys.readouterr().out
    out = tmp_path / "engine"
    assert orjson.loads((out / "settings.json").read_bytes())["min_rounds"] >= 1
    assert orjson.loads((out / "proof.json").read_bytes())["later_matches"] == 120
    assert {c["verdict"] for c in orjson.loads((out / "tendencies.json").read_bytes())} >= {"Prepare"}


def test_command_says_what_to_run_when_there_are_no_rounds(tmp_path, monkeypatch):
    monkeypatch.setenv("SCOUT_LOCAL_DIR", str(tmp_path))
    with pytest.raises(SystemExit, match="python -m pipeline"):
        command.main()
