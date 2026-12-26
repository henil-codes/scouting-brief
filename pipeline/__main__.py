"""Build the clean rounds.

python -m pipeline       all matches; ones already done are skipped
python -m pipeline 6     quick try on the 6 largest files
"""
import hashlib
import os
import sys
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from pipeline.clean import clean_series
from pipeline.feed import read_feed
from pipeline.paths import clean_dir, data_dir
from pipeline.store import SUFFIX, Summary, read_summary, save
from pipeline.supplement import read_supplement
from pipeline.tables import Tables, read_tables

# docs/FINDINGS.md
EXPECTED_ROUNDS, EXPECTED_MAPS = 40_595, 1_983

_data: Path
_out: Path
_tables: Tables


def _start_worker(data: Path, out: Path) -> None:
    global _data, _out, _tables
    _data, _out, _tables = data, out, read_tables(data)


def _build(path: Path) -> tuple[str, Summary | None, str | None]:
    series_id = path.name.split("_")[1]
    try:
        supplement = read_supplement(_data / "val-ability-supplements" / f"{series_id}.jsonl.zst")
        return series_id, save(_out, series_id, clean_series(series_id, read_feed(path), supplement, _tables)), None
    except Exception as ex:  # nothing was saved, so the next run tries this match again
        return series_id, None, repr(ex)


def _stamp(data: Path) -> str:
    """Changes when this code or the lookup tables change, so old results are never reused."""
    files = [*sorted(Path(__file__).parent.glob("*.py")), data / "val" / "series.csv",
             data / "meta" / "games.csv", data / "meta" / "rosters.csv"]
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()


def main(args: list[str]) -> int:
    data, out = data_dir(), clean_dir()
    out.mkdir(parents=True, exist_ok=True)
    stamp, stamp_file = _stamp(data), out / "stamp.txt"
    if not stamp_file.exists() or stamp_file.read_text() != stamp:
        for old in out.glob(f"*{SUFFIX}"):
            old.unlink()
        stamp_file.write_text(stamp)

    paths = sorted((data / "val").glob("events_*"), key=os.path.getsize, reverse=True)
    if args:
        paths = paths[:int(args[0])]
    done = {p: out / f"{p.name.split('_')[1]}{SUFFIX}" for p in paths}
    todo = [p for p in paths if not done[p].exists()]
    summaries = [read_summary(done[p]) for p in paths if p not in set(todo)]
    failed: list[str] = []
    began = time.monotonic()
    if todo:
        with Pool(min(os.cpu_count() or 1, len(todo)), _start_worker, (data, out)) as pool:
            for i, (series_id, summary, error) in enumerate(pool.imap_unordered(_build, todo), 1):
                if summary:
                    summaries.append(summary)
                else:
                    failed.append(series_id)
                    print(f"FAILED {series_id}: {error}", flush=True)
                if i % 100 == 0:
                    print(f"{i} of {len(todo)} matches, {time.monotonic() - began:.0f} s", flush=True)

    rounds, maps = sum(s.rounds for s in summaries), sum(s.maps for s in summaries)
    dropped: Counter[str] = Counter()
    for s in summaries:
        dropped.update(s.dropped)
    wrong = sum(len(s.score_mismatches) for s in summaries)
    print(f"{len(summaries)} matches ({len(todo)} new, {time.monotonic() - began:.0f} s): {rounds:,} rounds, {maps:,} maps")
    print("Rounds left out:")
    for reason, n in dropped.most_common():
        print(f"  {n:>6,}  {reason}")
    print(f"Maps that do not match the official score: {wrong}")
    ok = not failed and not wrong
    if failed:
        print(f"{len(failed)} match(es) failed and were not saved. Run again to retry them: {', '.join(sorted(failed))}")
    if not args:
        same = (rounds, maps) == (EXPECTED_ROUNDS, EXPECTED_MAPS)
        ok = ok and same
        print(f"docs/FINDINGS.md: {EXPECTED_ROUNDS:,} rounds, {EXPECTED_MAPS:,} maps: {'same' if same else 'DIFFERENT'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
