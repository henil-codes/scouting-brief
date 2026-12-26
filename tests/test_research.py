"""Runs the research extractor and loader on a tiny made-up match (synthetic data only)."""
import csv
import json
import os
import pickle
import subprocess
import sys
from pathlib import Path

import pytest
import zstandard

RESEARCH = Path(__file__).resolve().parent.parent / "research"
SID, GID = "1", "synthetic-game"
TEAMS = {"t1": "attacker", "t2": "defender"}


def event(kind, rnd, **extra):
    state = {"games": [{"id": GID, "segments": [{"sequenceNumber": rnd}]}]}
    return {"type": kind, "seriesState": state, **extra}


def freeze(rnd, score, sides=TEAMS):
    """End of freeze time, with one bench player on the first team."""
    teams = [{
        "id": t, "name": f"Synthetic {t}", "side": side, "score": score[t],
        "players": [{"id": f"{t}p{i}", "name": f"Fake {t} {i}"} for i in range(6 if t == "t1" else 5)],
    } for t, side in sides.items()]
    game = {"id": GID, "map": {"name": "fakemap"}, "segments": [{"sequenceNumber": rnd}], "teams": teams}
    return {"type": "round-ended-freezetime", "seriesState": {"games": [game]}}


def won(rnd, team):
    return event("team-won-round", rnd, actor={"id": team, "state": {"round": {"winType": "made-up"}}})


START, END = {"type": "grid-started-feed"}, {"type": "grid-ended-feed"}
MATCH = [
    START,
    freeze(1, {"t1": 0, "t2": 0}), won(1, "t1"),
    # Round 2 is awarded without play: its win arrives before its freeze time ends.
    won(2, "t2"), freeze(2, {"t1": 1, "t2": 1}),
    # Round 3 is void: nobody wins it, but it uses up a number.
    freeze(3, {"t1": 1, "t2": 1}),
    # Round 4 is won, rolled back, then replayed with the other result.
    freeze(4, {"t1": 1, "t2": 1}), won(4, "t1"),
    event("team-!won-round", 4, actor={"id": "t1", "state": {}}),
    freeze(4, {"t1": 1, "t2": 1}), won(4, "t2"),
    # The sides swap here, so this is the second pistol round.
    freeze(5, {"t1": 1, "t2": 2}, {"t1": "defender", "t2": "attacker"}), won(5, "t1"),
    END,
]


@pytest.fixture
def world(tmp_path):
    data = tmp_path / "data"
    (data / "val").mkdir(parents=True)
    (data / "meta").mkdir()

    def table(path, rows):
        with open(data / path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, rows[0])
            w.writeheader()
            w.writerows(rows)

    table("val/series.csv", [{"series_id": SID, "event": "Synthetic Cup"}])
    table("meta/games.csv", [{"title": "val", "series_id": SID, "game_id": GID, "session_valid": "True",
                              "started_at": "2025-01-01T00:00:00Z"}])
    table("meta/rosters.csv", [
        {"title": "val", "series_id": SID, "game_id": GID, "player_id": f"{t}p{i}",
         "participation_status": "inactive" if i == 5 else "active"}
        for t in TEAMS for i in range(6 if t == "t1" else 5)])
    return tmp_path


def write_feed(world, events):
    lines = [json.dumps({"occurredAt": f"2025-01-01T00:00:{i:02d}Z", "events": [e]}, separators=(",", ":"))
             for i, e in enumerate(events)]
    raw = "\n".join(lines).encode()
    (world / "data" / "val" / f"events_{SID}_grid.jsonl.zst").write_bytes(zstandard.compress(raw))


def run(world, *args):
    env = {**os.environ, "STL_DATA_DIR": str(world / "data"), "SCOUT_LOCAL_DIR": str(world / "local")}
    return subprocess.run([sys.executable, *args], cwd=RESEARCH, env=env, capture_output=True, text=True)


def load(world):
    out = world / "rounds.pkl"
    done = run(world, "-c", f"import pickle,load;pickle.dump(load.rounds(),open({str(out)!r},'wb'))")
    assert done.returncode == 0, done.stderr
    return pickle.loads(out.read_bytes())


def test_winners_go_to_their_own_round_and_void_rounds_are_skipped(world):
    write_feed(world, MATCH)
    assert run(world, "extract.py").returncode == 0
    got = load(world)
    assert [(r["feed_rnd"], r["rnd"], r["win"]) for r in got] == [(1, 1, "t1"), (2, 2, "t2"), (4, 3, "t2"), (5, 4, "t1")]
    assert [r["pistol"] for r in got] == [True, False, False, True]


def test_bench_players_are_removed(world):
    write_feed(world, MATCH)
    run(world, "extract.py")
    for r in load(world):
        assert len(r["pl"]) == 10
        assert "t1p5" not in r["pl"]


@pytest.mark.parametrize("broken", [
    MATCH[:-1],
    [START, {"type": "round-ended-freezetime"}, END],
], ids=["truncated", "bad event"])
def test_failed_file_is_reported_not_saved_and_retried(world, broken):
    write_feed(world, broken)
    first = run(world, "extract.py")
    assert first.returncode != 0
    assert f"FAILED {SID}" in first.stdout
    assert list((world / "local" / "rounds").iterdir()) == []

    write_feed(world, MATCH)
    assert run(world, "extract.py").returncode == 0
    assert len(load(world)) == 4
