"""Write the app's JSON from the clean rounds to web/public/data/, which git ignores.

python -m pipeline.export     needs the clean rounds from `python -m pipeline`
"""
from pipeline.export.build import build, write
from pipeline.paths import ROOT
from pipeline.store import read_rounds

OUT = ROOT / "web" / "public" / "data"


def main() -> int:
    files = build(read_rounds(), synthetic=False)
    size = write(OUT, files)
    print(f"Wrote {len(files)} files ({size / 1e6:.1f} MB) to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
