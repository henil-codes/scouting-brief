"""Check the app's JSON against web/src/data/types.ts with the TypeScript compiler.

python scripts/check_types.py             checks fixtures/synthetic/
python scripts/check_types.py FOLDER      checks another export, such as web/public/data

Needs `npm install` in web/. Each file is written out as a typed TypeScript value, so a missing,
extra or wrongly typed field is an error.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
KINDS = {"index.json": "Index", "proof.json": "Proof", "maps/*.json": "LeagueMap", "teams/*.json": "TeamFile"}


def compiler() -> str | None:
    return shutil.which("tsc", path=str(WEB / "node_modules" / ".bin"))


def check(folder: Path) -> tuple[int, str]:
    """Number of files checked, and the compiler's errors (empty if all is well)."""
    tsc = compiler()
    if tsc is None:
        raise SystemExit("TypeScript is not installed. Run `npm install` in web/ first.")
    types = (WEB / "src" / "data" / "types").as_posix()
    with tempfile.TemporaryDirectory() as tmp:
        count = 0
        for pattern, kind in KINDS.items():
            paths = sorted(folder.glob(pattern))
            if not paths:
                raise SystemExit(f"No {pattern} in {folder}")
            for path in paths:
                count += 1
                name = path.relative_to(folder).as_posix().replace("/", "_").removesuffix(".json")
                (Path(tmp) / f"{name}.ts").write_text(
                    f'import type {{ {kind} }} from "{types}";\n'
                    f"export const value: {kind} = {path.read_text(encoding='utf-8')};\n", encoding="utf-8")
        done = subprocess.run(
            [tsc, "--noEmit", "--strict", "--pretty", "false", "--target", "ES2022", "--module", "ESNext",
             "--moduleResolution", "bundler", *map(str, sorted(Path(tmp).glob("*.ts")))],
            capture_output=True, text=True, cwd=tmp)
        return count, (done.stdout + done.stderr).strip() if done.returncode else ""


def main() -> int:
    folder = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "fixtures" / "synthetic"
    count, errors = check(folder)
    if errors:
        # Errors can quote values, so show only the first few.
        print("\n".join(line[:300] for line in errors.splitlines()[:10]))
        return 1
    print(f"{count} files match web/src/data/types.ts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
