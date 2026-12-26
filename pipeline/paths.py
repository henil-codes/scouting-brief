"""Where the licensed data lives, and where the clean rounds go (git-ignored)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    path = Path(os.environ.get("STL_DATA_DIR", ROOT.parent / "stl-hackathon-2026-grid-starter")).resolve()
    if not (path / "val" / "series.csv").exists():
        raise SystemExit(f"Match data not found in {path}. Set STL_DATA_DIR to your clone of the starter repo.")
    return path


def clean_dir() -> Path:
    return Path(os.environ.get("SCOUT_LOCAL_DIR", ROOT / ".data")).resolve() / "clean"
