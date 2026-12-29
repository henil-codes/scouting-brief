import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_no_data import EXPORT_MARKER, problem


@pytest.mark.parametrize("path,blob", [
    ("a/events_1_grid.jsonl.zst", b""),
    (".data/rounds.json", b"{}"),
    ("web/public/data/brief.json", b"{}"),
    ("notes/sample.json", b'{"seriesState": {}}'),
    ("export.csv", b"title,series_id,game_id\n"),
    ("big.json", b"x" * 1_000_001),
    ("fixtures/synthetic/big.json", b"x" * 1_000_001),
    # Extracts whose fields were renamed, so no marker gives them away
    ("export.csv", b"team,rate\n"),
    ("docs/rates.JSON", b"{}"),
    ("web/src/brief.json", b"{}"),
    ("fixtures/real/brief.json", b"{}"),
    ("notes/fixtures/synthetic/brief.json", b"{}"),
    # A config name in the wrong place, and match data under an allowed name
    ("notes/package.json", b"{}"),
    ("web/package.json", b'{"seriesState": {}}'),
    ("fixtures/synthetic/copy.json", b'{"grid_event_id": "1"}'),
    # A brief exported or printed from the app
    ("docs/brief-team-map.md", b"# Scouting brief\n\n**Contains licensed match data. Do not publish"),
    ("docs/brief.pdf", b"%PDF"),
])
def test_blocks_match_data(path, blob):
    assert problem(path, blob)


@pytest.mark.parametrize("path,blob", [
    ("research/extract.py", b"seriesState"),
    ("fixtures/synthetic/brief.json", b'{"synthetic": true}'),
    ("fixtures/synthetic/teams.csv", b"team,rate\n"),
    ("docs/DATA.md", b"seriesState"),
    (".claude/settings.json", b"{}"),
    ("web/package.json", b"{}"),
    ("web/tsconfig.app.json", b"{}"),
    ("web/package-lock.json", b"x" * 1_000_001),
])
def test_allows_project_files(path, blob):
    assert problem(path, blob) is None


def test_knows_the_line_the_app_writes_into_exports():
    credits = Path(__file__).resolve().parent.parent / "web/src/lib/credits.ts"
    assert EXPORT_MARKER.decode() in credits.read_text(encoding="utf-8")
