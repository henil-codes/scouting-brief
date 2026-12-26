"""Where the licensed data lives, and where local working files go (git-ignored)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("STL_DATA_DIR", ROOT.parent / "stl-hackathon-2026-grid-starter")).resolve()
LOCAL = Path(os.environ.get("SCOUT_LOCAL_DIR", ROOT / ".data")).resolve()
CACHE = LOCAL / "rounds"
ROUNDS = LOCAL / "rounds.pkl"
CACHE.mkdir(parents=True, exist_ok=True)
if not (DATA_DIR / "val" / "series.csv").exists():
    raise SystemExit(f"Match data not found in {DATA_DIR}. Set STL_DATA_DIR to your clone of the starter repo.")
