"""The app's JSON files, on made-up rounds only. Synthetic: no real teams, players or data."""
import random
from dataclasses import asdict, replace
from typing import get_args

import orjson
import pytest

from pipeline.export import synthetic
from pipeline.export.build import _example, build, write
from pipeline.export.collect import CELL_CM, Collector, Places, Seen, pick
from pipeline.export.schema import Cell, Example, ReviewRound, TeamFile, Tendency
from pipeline.engine.measures import Key
from pipeline.engine.verdict import Reason
from pipeline.schema import Cast, Kill
from scripts import check_types
from tests.test_engine import cast, make_round

FIXTURES = synthetic.OUT


@pytest.fixture(scope="module")
def files():
    return build(synthetic.rounds(), synthetic=True)


def saved(name):
    return orjson.loads((FIXTURES / name).read_bytes())


def team_files():
    return [orjson.loads(p.read_bytes()) for p in sorted((FIXTURES / "teams").glob("*.json"))]


def op_kill(t, killer, victim, position=(100.0, 100.0), kind="kill"):
    return Kill(t, kind, killer, victim, "operator", position, None)


def collected(*rounds):
    c = Collector()
    for r in rounds:
        c.add(r)
    return c


# --- The made-up files ---

def test_the_committed_files_are_what_the_code_makes(files, tmp_path):
    write(tmp_path, files)
    made = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*.json")}
    kept = {p.relative_to(FIXTURES): p.read_bytes() for p in FIXTURES.rglob("*.json")}
    assert made.keys() == kept.keys()
    old = [str(name) for name in made if orjson.loads(made[name]) != orjson.loads(kept[name])]
    assert not old, "run `python -m pipeline.export.synthetic`"


def test_the_made_up_files_cover_every_case_the_app_must_show():
    assert saved("index.json")["synthetic"] is True
    cards = [t for f in team_files() for t in f["tendencies"]]
    assert {t["verdict"] for t in cards} == {"Prepare", "Watch", "Ignore", "Not enough data", None}
    assert {t["reason"] for t in cards if t["reason"]} == set(get_args(Reason))
    assert {w for t in cards for w in t["warnings"]} == {"roster has changed", "evidence is old"}
    assert {t["raw_gap"] > 0 for t in cards if t["verdict"] == "Prepare"} == {True, False}


@pytest.mark.skipif(check_types.compiler() is None, reason="needs `npm install` in web/")
def test_the_files_match_the_typescript_types(tmp_path):
    assert check_types.check(FIXTURES)[1] == ""
    broken = tmp_path / "broken"
    for path in FIXTURES.rglob("*.json"):
        value = orjson.loads(path.read_bytes())
        if path.name == "s1.json":
            value["position"] = 1
            value["tendencies"][0]["verdict"] = "Maybe"
            del value["newest_match"]
        target = broken / path.relative_to(FIXTURES)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(orjson.dumps(value))
    assert "teams_s1.ts" in check_types.check(broken)[1]


# --- No exact positions ---

def test_positions_become_cell_numbers():
    p = Places()
    for position in ((0.0, 0.0), (CELL_CM - 0.1, 5.0), (CELL_CM, 0.0), (-0.1, -CELL_CM - 1), None):
        p.add(position)
    out = p.export()
    assert out.cells == (Cell(-1, -2, 1), Cell(0, 0, 2), Cell(1, 0, 1))
    assert (out.total, out.located) == (5, 4)


def test_no_exact_position_or_player_reaches_the_files():
    place = (1234.56, 7890.12)
    rounds = [replace(
        r, casts=tuple(replace(c, position=(*place, 3456.78), view=(0.98765, 0.0, 0.0)) for c in r.casts),
        kills=tuple(replace(k, killer_position=place, victim_position=place) for k in r.kills))
        for r in synthetic.rounds()]
    text = orjson.dumps({k: asdict(v) for k, v in build(rounds, synthetic=True).items()}).decode()
    assert '{"x":0,"y":3,"count":' in text
    for secret in ("1234.", "7890.", "3456.", "0.98765", "position", '"view"', "-p0", "Synthetic s"):
        assert secret not in text


# --- Totals ---

def test_operator_rounds_count_full_buys_and_kills_count_all_rounds():
    c = collected(
        make_round(operators=["t2"], kills=[op_kill(9, "t2p0", "t1p0"), op_kill(12, "t2p0", "t2p1", kind="teamkill"),
                                            Kill(15, "kill", "t2p0", "t1p1", "fake-rifle", None, None)]),
        make_round(operators=["t2"], pistol=True, kills=[op_kill(9, "t2p0", "t1p0")]),
        make_round())
    t = c.team_maps("t2")[0].defence
    assert (t.rounds, t.full_buy_rounds, t.operator_rounds, t.operator_kills.total) == (3, 2, 1, 2)
    assert c.team_maps("t2")[0].attack.rounds == 0
    assert c.league_maps()[0].defence == t


def test_early_abilities_leave_out_later_ones():
    c = collected(make_round(casts=[Cast(20, "t1p0", "fake-smoke", None, (1, 1, 0), None), cast(20.1, "t1p0")]))
    assert c.team_maps("t1")[0].attack.early_abilities.total == 1


def test_index_counts_each_round_once_for_the_league(files):
    assert sum(m.rounds for m in files["index.json"].maps) == synthetic.MATCHES * synthetic.ROUNDS


# --- Rounds to review ---

def seen(series, number):
    return Seen(series, series, series, ReviewRound(series, "Synthetic Cup", "x", number, 0, 0, 1.0, None, None))


def test_review_takes_two_rounds_per_match_and_at_most_eight():
    rounds = [seen(s, n) for s in "edcba" for n in (1, 2, 3)]
    assert [(r.date, r.round) for r in pick(rounds)] == [(s, n) for s in "edcb" for n in (1, 2)]


def test_review_takes_more_from_one_match_rather_than_show_fewer_than_three():
    assert [r.round for r in pick([seen("a", n) for n in range(1, 6)])] == [1, 2, 3]


def test_matching_rounds_fit_the_direction_of_the_gap_newest_first():
    key = Key("t2", "fakemap", "defence", "operator")
    c = collected(make_round("1", day=1, number=2, operators=["t2"]), make_round("2", day=2, number=5, operators=["t2"]),
                  make_round("2", day=2, number=4, operators=["t2"]), make_round("3", day=3, number=6))
    assert [s.review.round for s in c.matching(key, 0.5, above=True)] == [4, 5, 2]
    assert [s.review.round for s in c.matching(key, 0.5, above=False)] == [6]


def test_a_review_round_is_told_from_the_teams_side():
    r = make_round(day=1, number=8, operators=["t2"], casts=[cast(7, "t2p1"), cast(3.14, "t2p0")],
                   kills=[op_kill(41.26, "t2p0", "t1p0"), op_kill(22.22, "t2p0", "t1p1")])
    r = replace(r, attacker=replace(r.attacker, score_before=5), defender=replace(r.defender, score_before=2))
    c = collected(r)
    found = c.matching(Key("t2", "fakemap", "defence", "operator"), 0.5, above=True)[0].review
    assert (found.opponent, found.score, found.opponent_score) == ("Synthetic t1", 2, 5)
    assert (found.round, found.value, found.moment, found.seconds) == (8, 1.0, "first Operator kill", 22.2)
    early = c.matching(Key("t2", "fakemap", "defence", "early_abilities"), 0.5, above=True)[0].review
    assert (early.value, early.moment, early.seconds) == (2.0, "first early ability", 3.1)
    quiet = c.matching(Key("t1", "fakemap", "attack", "operator"), 0.5, above=False)[0].review
    assert (quiet.value, quiet.moment, quiet.seconds) == (0.0, None, None)


def test_a_picked_up_operator_is_not_the_moment_of_a_round_without_one():
    c = collected(make_round(kills=[op_kill(30, "t2p0", "t1p0")]))
    found = c.matching(Key("t2", "fakemap", "defence", "operator"), 0.5, above=False)[0].review
    assert (found.value, found.moment, found.seconds) == (0.0, None, None)


def test_only_noticeable_habits_with_enough_data_get_rounds():
    for t in (t for f in team_files() for t in f["tendencies"]):
        shown = t["verdict"] in ("Prepare", "Watch") or t["reason"] == "expected to fade"
        assert (t["matching_rounds"] is not None) == shown
        assert (3 if shown else 0) <= len(t["rounds_to_review"]) <= (min(8, t["matching_rounds"]) if shown else 0)


# --- Writing ---

def test_every_invented_team_gets_a_file(files):
    teams = synthetic.TEAMS + (synthetic.RETIRED, synthetic.NEWCOMER) + synthetic.other_teams(random.Random(0))
    assert len({t.id for t in teams}) == len({t.name for t in teams}) == len(teams)
    assert {t.id for t in files["index.json"].teams} == {t.id for t in teams}


def test_the_example_shows_a_habit_to_prepare_for_and_one_that_fades(files):
    example = files["index.json"].example
    cards = [t for t in files[f"teams/{example.team}.json"].tendencies if t.map == example.map and t.verdict]
    fading = {t.measure for t in cards if t.reason == "expected to fade"}
    prepare = {t.measure for t in cards if t.verdict == "Prepare"}
    assert fading and prepare and not fading & prepare
    assert not any(t.warnings or t.verdict == "Not enough data" for t in cards)


def test_the_example_is_the_clearest_one_or_none():
    def card(measure, verdict, reason, gap, warnings=(), map="fakemap"):
        return Tendency(map, "attack", measure, verdict, reason, 0, 30, 0, 200, gap, gap / 2, 5, 1, warnings, None, ())

    def team(id, *cards):
        return TeamFile(id, id, "2030-01-01", cards, ())

    prepare = card("early_abilities", "Prepare", "likely to repeat", 1.0)
    small, large = (card("operator", "Ignore", "expected to fade", g) for g in (0.12, -0.2))
    assert _example([team("a", prepare, small), team("b", prepare, large)]) == Example("b", "fakemap")
    assert _example([
        team("a", prepare), team("b", large), team("c", prepare, replace(large, warnings=("evidence is old",))),
        team("d", prepare, replace(large, map="othermap")), team("e", replace(prepare, measure="operator"), large),
        team("f", prepare, large, card("operator", "Not enough data", "few team rounds", 0.3)),
    ]) is None


def test_a_new_export_removes_teams_that_are_gone(files, tmp_path):
    (tmp_path / "teams").mkdir()
    (tmp_path / "teams" / "gone.json").write_text("{}")
    write(tmp_path, files)
    assert {p.name for p in (tmp_path / "teams").iterdir()} == {f"{t.id}.json" for t in files["index.json"].teams}
