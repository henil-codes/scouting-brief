import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_no_data import problem


@pytest.mark.parametrize("path,blob", [
    ("a/events_1_grid.jsonl.zst", b""),
    (".data/rounds.json", b"{}"),
    ("web/public/data/brief.json", b"{}"),
    ("notes/sample.json", b'{"seriesState": {}}'),
    ("export.csv", b"title,series_id,game_id\n"),
    ("big.json", b"x" * 1_000_001),
])
def test_blocks_match_data(path, blob):
    assert problem(path, blob)


@pytest.mark.parametrize("path,blob", [
    ("research/extract.py", b"seriesState"),
    ("fixtures/synthetic/brief.json", b'{"synthetic": true}'),
    ("docs/DATA.md", b"seriesState"),
    ("web/package-lock.json", b"x" * 1_000_001),
])
def test_allows_project_files(path, blob):
    assert problem(path, blob) is None
