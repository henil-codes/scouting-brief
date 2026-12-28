# Scouting brief (Cloud9 x JetBrains hackathon, Category 1)

A tool for VALORANT coaches. It says which opponent tendencies are likely to repeat next match (Prepare), which are uncertain (Watch) and which are probably noise (Ignore), with the evidence.

Solo project by Henil: strong in TypeScript and React, less experienced in statistics, so explain statistical choices in plain words. Deadline: Jan 12, 2027, 2:00 pm Toronto. Target: submit Jan 11.

Read before working on the matching area:
- `docs/PLAN.md`: scope, schedule, architecture
- `docs/DATA.md`: data format and traps
- `docs/FINDINGS.md`: results the product rests on

## Rules that cannot be broken

1. **Never commit match data** or any file that contains it, even to a private repo. Never upload it anywhere. Local working files go in `.data/`, app data in `web/public/data/`. Both are ignored by git.
2. Stage files by name. Never use `git add -A`, `git add .`, `--force` or `--no-verify`.
3. Read data from `STL_DATA_DIR` (default `../stl-hackathon-2026-grid-starter`). Never write to it.
4. Never print whole events or large extracts into this chat. Look at field names, counts and one trimmed record.
5. Tests and committed examples use made-up data only, with invented teams and players, labelled synthetic.
6. No Riot art, logos, minimaps or icons. No live-match features, skill ratings, betting, or lookups of players in other sources.
7. Never invent a number. Every figure on screen comes from pipeline output and shows its sample size.
8. Offer 2-3 responses to a tendency, each with an assumption and a risk. Never one "do this" answer.

## Product decisions

- Show both the raw gap from the league average and the smaller gap to expect next match.
- Verdicts start with Operator use and early ability use. Timing (first kill, plant) is context only and gets no verdict.
- When there is too little evidence, say "Not enough data" instead of giving a verdict.
- Say "tendency", not "weakness". Label estimates as estimates.
- No backend or database. Python writes JSON files, the React app reads them.
- Out of scope: animated plans, player routes, lineup or credit checker, what-if switches, landing-zone prediction. If asked for one, say what it would delay.

## Stack

- `research/`: tested exploratory scripts. Reference for logic, not product code.
- `pipeline/`: typed Python 3.11+ package, tested with pytest
- `web/src/data/types.ts` and `pipeline/export/schema.py`: the app's JSON, change both together
- `web/`: React, TypeScript (strict), Vite, Tailwind, Canvas 2D, tested with Vitest
- `fixtures/synthetic/`: made-up data so the app runs without the match data

## Commands

```
python scripts/check_no_data.py --all    # must pass before every push
python -m pytest
python -m pipeline 6                     # clean rounds from the 6 largest files
python -m pipeline                       # all matches, then checks totals
python -m pipeline.engine                # verdict cut-offs, hold-out scores and team cards
python -m pipeline.export                # app data to web/public/data/
python -m pipeline.export.synthetic      # recreate fixtures/synthetic/ after changing the export
python scripts/check_types.py            # JSON against web/src/data/types.ts, needs npm install in web/
cd web && npm run dev                    # app on the made-up data
cd web && npm run dev:real               # app on web/public/data/, local only
cd web && npm test                       # app tests on the made-up data
cd web && npm run test:real              # every real opponent and map, about 30 seconds
cd web && npm run build                  # typecheck and build to web/dist/synthetic/
python research/extract.py 6             # quick run on the 6 largest files
python research/timing.py                # timing hold-out test, needs baselines.py first
```

Add new commands here as you create them.

## How to work

- Small steps. Plan first when a change touches more than two files.
- Use only earlier matches when testing a prediction. Looking at later ones makes results falsely good.
- Run the tests before saying something is done, and say plainly when something fails.
- After each finished step, draft the `AI_SHOWCASE.md` entry and update `README.md` if commands or features changed, then show Henil both before committing. Never make up prompts, results or JetBrains features used.
