"""Stop licensed match data from being committed. Runs as the git pre-commit hook.

python scripts/check_no_data.py          checks staged files
python scripts/check_no_data.py --all    checks every tracked file
"""
import subprocess
import sys
from pathlib import PurePosixPath

BAD_SUFFIX = {".zst", ".jsonl", ".parquet", ".sqlite", ".db", ".duckdb", ".pkl", ".pickle", ".npy", ".npz", ".feather", ".pdf"}
BAD_PARTS = {".data", "stl-hackathon-2026-grid-starter", "val-ability-supplements"}
DATA_SUFFIX = {".json", ".csv", ".tsv", ".txt", ".html", ".ipynb", ".js", ".log"}
MARKERS = (b"seriesState", b"grid_event_id", b"occurredAt", b"frame_before", b"series_id,game_id")
# Written into every brief the app exports from the match data (web/src/lib/credits.ts).
EXPORT_SUFFIX = {".md", ".markdown", ".txt", ".html"}
EXPORT_MARKER = b"Contains licensed match data."
MAX_BYTES = 1_000_000
SIZE_OK = {"package-lock.json"}
# JSON and CSV are blocked unless listed here or in fixtures/synthetic/.
TABLE_SUFFIX = {".json", ".csv"}
CONFIG_DIRS = {".", "web"}
CONFIG_NAMES = {"package.json", "package-lock.json", "tsconfig.json", "tsconfig.app.json", "tsconfig.node.json"}
CONFIG_PATHS = {".claude/settings.json"}
IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def is_known_config(p: PurePosixPath) -> bool:
    return str(p) in CONFIG_PATHS or (str(p.parent) in CONFIG_DIRS and p.name in CONFIG_NAMES)


def problem(path: str, blob: bytes) -> str | None:
    p = PurePosixPath(path)
    if BAD_PARTS & set(p.parts) or path.startswith("web/public/data/"):
        return "is in a folder reserved for match data"
    if p.suffix.lower() in BAD_SUFFIX:
        return f"has a data file type ({p.suffix})"
    if p.suffix.lower() in DATA_SUFFIX and any(m in blob for m in MARKERS):
        return "contains field names from the match data"
    if p.suffix.lower() in EXPORT_SUFFIX and EXPORT_MARKER in blob:
        return "is a brief exported from the match data"
    if p.suffix.lower() in TABLE_SUFFIX and p.parts[:2] != ("fixtures", "synthetic") and not is_known_config(p):
        return "is a JSON or CSV file outside fixtures/synthetic/ and is not a known config file"
    if len(blob) > MAX_BYTES and p.name not in SIZE_OK and p.suffix.lower() not in IMAGE:
        return "is larger than 1 MB"
    return None


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def main() -> int:
    if "--all" in sys.argv:
        names = git("ls-files", "-z")
    else:
        names = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    bad = []
    for name in filter(None, names.decode("utf-8").split("\0")):
        why = problem(name, git("show", f":{name}"))
        if why:
            bad.append(f"  {name}: {why}")
    if bad:
        print("Commit blocked. The match data licence forbids committing these files:")
        print("\n".join(bad))
        print("Unstage them with: git restore --staged <file>")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
