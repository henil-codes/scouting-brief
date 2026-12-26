"""One test or more per trap in docs/DATA.md, on made-up matches only."""
import pytest

from pipeline.__main__ import main
from pipeline.clean import clean_series
from pipeline.feed import read_feed
from pipeline.store import read_rounds
from pipeline.supplement import read_supplement
from pipeline.tables import read_tables
from synthetic_match import GID, SID, SWAPPED, T1, T2, Match, players, supplement_cast, write


@pytest.fixture
def match():
    m = Match()
    m.feed_start()
    return m


@pytest.fixture
def build(tmp_path):
    def run(match, score, **kwargs):
        if match.lines[-1]["events"][0]["type"] != "grid-ended-feed":
            match.feed_end()
        write(tmp_path, match, score, **kwargs)
        return clean_series(SID, read_feed(tmp_path / "val" / f"events_{SID}_grid.jsonl.zst"),
                            read_supplement(tmp_path / "val-ability-supplements" / f"{SID}.jsonl.zst"),
                            read_tables(tmp_path))
    return run


# --- Partial state ---

def test_partial_state_at_freeze_end_is_refused(match, build):
    match.freeze_end(1, full=False)
    with pytest.raises(ValueError, match="without a full state"):
        build(match, (0, 0))


def test_field_missing_from_a_partial_state_is_unknown_not_zero(match, build):
    match.round_start(1)
    match.freeze_end(1)
    match.kill(1, "t1p0", "t2p0", located=False)
    match.win(1, T1)
    [r] = build(match, (1, 0)).rounds
    assert r.kills[0].killer_position is None
    # Later partial states do not wipe what the full state said.
    assert r.players[0].items == ("fake-rifle",)
    assert r.players[0].ability_charges == {"fake-smoke": 2, "fake-ultimate": None}


# --- Rollbacks ---

def test_restarted_map_is_dropped_and_its_replay_kept(match, build):
    match.game = "abandoned-game"
    match.play(1, T2)
    match.add("series-!started-game", target="abandoned-game")
    match.game = GID
    match.play(1, T1)
    got = build(match, (1, 0))
    assert [(r.game_id, r.winner_id) for r in got.rounds] == [(GID, T1)]
    assert got.dropped == {"map restarted under a new id": 1}
    assert got.score_mismatches == []


def test_round_rolled_back_and_replayed_keeps_only_the_replay(match, build):
    lines = [match.round_start(1), match.cast("t1p0"), match.freeze_end(1), match.cast("t1p1"),
             match.kill(1, "t1p0", "t2p0"), match.plant(1, "t1p0"), match.win(1, T1)]
    for n in reversed(lines):
        match.undo(n)
    match.round_start(1)
    match.freeze_end(1)
    match.kill(1, "t2p3", "t1p3")
    match.win(1, T2)
    [r] = build(match, (0, 1)).rounds
    assert r.winner_id == T2
    assert [(k.killer_id, k.victim_id) for k in r.kills] == [("t2p3", "t1p3")]
    assert r.casts == ()
    assert r.plant is None


def test_rollback_across_a_round_boundary(match, build):
    """Officials notice a problem in round 2 and replay from the start of round 1."""
    lines = [match.round_start(1), match.freeze_end(1), match.kill(1, "t1p0", "t2p0"), match.win(1, T1),
             match.round_start(2), match.cast("t1p0"), match.freeze_end(2)]
    for n in reversed(lines):
        match.undo(n)
    match.play(1, T2)
    match.play(2, T2)
    got = build(match, (0, 2))
    assert [(r.number, r.winner_id, len(r.kills), len(r.casts)) for r in got.rounds] == [(1, T2, 0, 0), (2, T2, 0, 0)]


def test_play_can_resume_in_the_round_before_a_rolled_back_start(match, build):
    match.round_start(1)
    match.freeze_end(1)
    won = match.win(1, T1)
    match.undo(match.round_start(2))
    match.undo(won)
    match.cast("t1p0")
    match.win(1, T2)
    [r] = build(match, (0, 1)).rounds
    assert (r.winner_id, len(r.casts)) == (T2, 1)


def test_one_of_two_equal_events_can_be_rolled_back(match, build):
    match.round_start(1)
    match.freeze_end(1)
    match.cast("t1p0")
    match.undo(match.cast("t1p0"))
    match.win(1, T1)
    [r] = build(match, (1, 0)).rounds
    assert [c.t for c in r.casts] == [1.0]


def test_rolled_back_win_leaves_a_void_round(match, build):
    match.undo(match.play(1, T1))
    match.play(2, T2)
    got = build(match, (0, 1))
    assert [(r.feed_number, r.winner_id) for r in got.rounds] == [(2, T2)]
    assert got.dropped == {"void round, no winner": 1}


def test_rollback_of_something_never_seen_is_an_error(match, build):
    match.round_start(1)
    n = match.kill(1, "t1p0", "t2p0")
    match.undo(n)
    match.undo(n)
    with pytest.raises(ValueError, match="does not match an earlier event"):
        build(match, (0, 0))


# --- Sessions ---

def test_invalid_session_is_skipped(match, build):
    match.play(1, T1)
    got = build(match, (1, 0), games=[{"session_valid": "False"}])
    assert got.rounds == []
    assert got.dropped == {"session marked invalid": 1}


def test_second_session_starts_from_nothing(match, build):
    """Same game id in both sessions: a cast before the second one's first round must not join the first."""
    match.play(1, T1)
    match.feed_end()
    match.feed_start()
    match.cast("t1p0")
    match.play(1, T2)
    got = build(match, (1, 0), games=[{"session": 1}, {"session": 2, "team1_score": 0, "team2_score": 1}])
    assert [(r.session, r.number, r.winner_id, r.casts) for r in got.rounds] == [(1, 1, T1, ()), (2, 1, T2, ())]
    assert got.score_mismatches == []


# --- Supplement ---

def test_only_reliable_supplement_casts_are_used(match, build):
    match.round_start(1)
    match.freeze_end(1)
    good, bad, unlisted = match.cast("t1p0"), match.cast("t1p1"), match.cast("t1p2")
    match.win(1, T1)
    not_in_grid = {**supplement_cast(match, unlisted), "in_grid": False}
    [r] = build(match, (1, 0), supplement=[
        supplement_cast(match, good), supplement_cast(match, bad, quality="gap_exceeded"), not_in_grid,
    ]).rounds
    assert [c.position for c in r.casts] == [(11.0, 21.0, 31.0), None, None]
    assert [c.feed_position for c in r.casts] == [(10.0, 20.0)] * 3


def test_view_is_kept_as_a_3d_direction_and_positions_in_centimetres(match, build):
    match.round_start(1)
    match.freeze_end(1)
    n = match.cast("t1p0")
    match.win(1, T1)
    [r] = build(match, (1, 0), supplement=[supplement_cast(match, n)]).rounds
    assert r.casts[0].view == (0.6, 0.0, -0.8)
    assert r.casts[0].position == (11.0, 21.0, 31.0)
    assert r.players[0].position == (100.0, 200.0)


@pytest.mark.parametrize(("gap_ms", "low_rate"), [(200, False), (1000, True)])
def test_maps_sampled_once_a_second_are_marked(match, build, gap_ms, low_rate):
    match.round_start(1)
    match.freeze_end(1)
    n = match.cast("t1p0")
    match.win(1, T1)
    [r] = build(match, (1, 0), supplement=[supplement_cast(match, n, gap_ms=gap_ms)]).rounds
    assert r.low_rate_positions is low_rate


# --- Ids, not names ---

def test_teams_and_players_are_joined_on_ids(match, build):
    """Both teams have the same name, one is renamed, and every player is called the same."""
    match.play(1, T1, names={T1: "Twin", T2: "Twin"})
    match.play(2, T2, names={T1: "Renamed", T2: "Twin"})
    got = build(match, (1, 1))
    assert [(r.attacker.id, r.defender.id, r.winner_id) for r in got.rounds] == [(T1, T2, T1), (T1, T2, T2)]
    assert {p.id for p in got.rounds[0].players if p.team_id == T1} == set(players(T1))


# --- Pistol rounds ---

@pytest.mark.parametrize("last_of_half", [12, 13, 14])
def test_second_pistol_round_is_the_first_after_the_sides_swap(match, build, last_of_half):
    for n in range(1, last_of_half + 1):
        match.play(n, T1)
    match.play(last_of_half + 1, T2, SWAPPED)
    match.play(last_of_half + 2, T2, SWAPPED)
    got = build(match, (last_of_half, 2))
    assert [r.number for r in got.rounds if r.pistol] == [1, last_of_half + 1]


def test_overtime_side_swaps_are_not_pistol_rounds(match, build):
    match.play(1, T1)
    match.play(2, T2, SWAPPED)
    match.play(3, T1)
    match.play(4, T2, SWAPPED)
    assert [r.pistol for r in build(match, (2, 2)).rounds] == [True, True, False, False]


# --- Bench players ---

@pytest.mark.parametrize("bench", [1, 2])
def test_bench_players_are_removed_and_the_round_kept(match, build, bench):
    match.play(1, T1, bench=bench)
    [r] = build(match, (1, 0)).rounds
    assert sorted(p.id for p in r.players) == players(T1) + players(T2)


# --- Void and awarded rounds ---

def test_void_rounds_are_skipped_and_the_rest_renumbered(match, build):
    match.play(1, T1)
    match.round_start(2)
    match.freeze_end(2)
    match.play(3, T2)
    got = build(match, (1, 1))
    assert [(r.number, r.feed_number) for r in got.rounds] == [(1, 1), (2, 3)]
    assert got.dropped == {"void round, no winner": 1}
    assert got.score_mismatches == []


def test_void_first_round_moves_the_pistol_round(match, build):
    match.round_start(1)
    match.freeze_end(1)
    match.play(2, T1)
    match.play(3, T1)
    assert [(r.feed_number, r.pistol) for r in build(match, (2, 0)).rounds] == [(2, True), (3, False)]


@pytest.mark.parametrize("gap", [0, 1])
def test_awarded_round_gets_its_own_win_and_score(match, build, gap):
    match.play(1, T1)
    match.round_start(2)
    match.win(2, T2)  # arrives before the freeze time ends, sometimes with the same timestamp
    match.wait(gap - 1)
    match.freeze_end(2)
    match.play(3, T1)
    got = build(match, (2, 1))
    assert [(r.number, r.winner_id, r.awarded) for r in got.rounds] == [(1, T1, False), (2, T2, True), (3, T1, False)]
    # The feed's score for t2 already says 1 here. The clean record gives the score before the round.
    assert (got.rounds[1].attacker.score_before, got.rounds[1].defender.score_before) == (1, 0)
    assert (got.rounds[2].attacker.score_before, got.rounds[2].defender.score_before) == (1, 1)


# --- Clock and event order ---

def test_buy_phase_casts_belong_to_the_round_they_prepare(match, build):
    match.play(1, T1)
    match.round_start(2)
    match.cast("t1p0")
    match.wait(8)
    match.freeze_end(2)
    match.wait(4)
    match.cast("t2p0")
    match.win(2, T1)
    first, second = build(match, (2, 0)).rounds
    assert first.casts == ()
    assert [(c.player_id, c.t) for c in second.casts] == [("t1p0", -9.0), ("t2p0", 5.0)]


def test_plant_after_the_win_is_marked(match, build):
    match.round_start(1)
    match.freeze_end(1)
    match.win(1, T1)
    match.plant(1, "t1p0")
    match.round_start(2)
    match.freeze_end(2)
    match.plant(2, "t1p0")
    match.win(2, T1)
    assert [r.plant.after_win for r in build(match, (2, 0)).rounds] == [True, False]


def test_plant_credited_only_to_the_team_is_kept(match, build):
    match.round_start(1)
    match.freeze_end(1)
    match.plant(1, T1)
    match.win(1, T1)
    [r] = build(match, (1, 0)).rounds
    assert (r.plant.t, r.plant.player_id, r.plant.position) == (1.0, None, None)


def test_kill_kinds_are_told_apart(match, build):
    match.round_start(1)
    match.freeze_end(1)
    match.kill(1, "t1p0", "t2p0")
    match.kill(1, "t1p0", "t1p1", kind="player-teamkilled-player")
    match.kill(1, "t2p1", "t2p1", kind="player-selfkilled-player")
    match.win(1, T1)
    [r] = build(match, (1, 0)).rounds
    assert [(k.kind, k.weapon) for k in r.kills] == [("kill", "fake-rifle"), ("teamkill", None), ("selfkill", None)]


# --- Checks and the command ---

def test_wrong_or_missing_maps_are_reported(match, build):
    match.play(1, T1)
    got = build(match, (2, 0), games=[{}, {"game_id": "never-played"}])
    assert sorted(got.score_mismatches) == ["never-played", GID]


@pytest.fixture
def command(tmp_path, monkeypatch):
    monkeypatch.setenv("STL_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("SCOUT_LOCAL_DIR", str(tmp_path / "local"))
    return tmp_path


def test_command_saves_rounds_that_read_back_the_same(match, build, command, capsys):
    match.round_start(1)
    match.freeze_end(1)
    match.kill(1, "t1p0", "t2p0")
    n = match.cast("t1p0")
    match.plant(1, "t1p0")
    match.win(1, T1)
    supplement = [supplement_cast(match, n)]
    expected = build(match, (1, 0), supplement=supplement).rounds
    write(command / "data", match, (1, 0), supplement=supplement)
    assert main(["1"]) == 0
    assert list(read_rounds(command / "local" / "clean")) == expected
    assert "1 rounds, 1 maps" in capsys.readouterr().out
    # A second run reuses the file and reports the same totals.
    assert main(["1"]) == 0
    assert "(0 new" in (out := capsys.readouterr().out) and "1 rounds, 1 maps" in out


def test_command_rebuilds_when_the_tables_change(match, command, capsys):
    match.play(1, T1)
    match.feed_end()
    write(command / "data", match, (1, 0))
    assert main(["1"]) == 0
    write(command / "data", match, (1, 0), games=[{"session_valid": "False"}])
    assert main(["1"]) == 0
    assert "1 new" in capsys.readouterr().out
    assert list(read_rounds(command / "local" / "clean")) == []


def test_truncated_feed_is_not_saved_and_is_retried(match, command, capsys):
    match.play(1, T1)
    write(command / "data", match, (1, 0))
    assert main(["1"]) == 1
    assert f"FAILED {SID}" in capsys.readouterr().out
    assert list((command / "local" / "clean").glob("*.zst")) == []
    match.feed_end()
    write(command / "data", match, (1, 0))
    assert main(["1"]) == 0
    assert len(list(read_rounds(command / "local" / "clean"))) == 1
