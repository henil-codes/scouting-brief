# Scouting brief

A tool for professional VALORANT teams and their coaches. It says which opponent tendencies are likely to repeat, and which are probably noise.

Built for Sky's The Limit 2026, the Cloud9 x JetBrains Hackathon, Category 1.

## Status

Work in progress. Five parts exist today: the research, which tests which team habits predict the next match ([docs/FINDINGS.md](docs/FINDINGS.md)), the pipeline, which turns the match files into clean round records, the engine, which gives each tendency a verdict, the export, which writes the files the app reads, and the app. In the app you choose an opponent and a map, and see its tendencies ranked by verdict, with rounds to review, how often it holds an Operator and where its Operator kills happen, and where it uses early abilities compared with the league. Tendencies that may repeat come with 2-3 ways to respond, a one-page brief can be printed or saved as Markdown, and a proof page shows how often the verdicts held up. [docs/PLAN.md](docs/PLAN.md) describes what is still planned.

## Folders

| Folder | What is in it |
| --- | --- |
| `pipeline/` | Python package that turns match files into clean, typed round records |
| `pipeline/engine/` | Verdicts for each tendency, and the test of how often they hold up |
| `pipeline/export/` | Writes the app's JSON files: totals, grouped map cells and rounds to review |
| `web/` | The app, in React and TypeScript. The types of its data are in `src/data/types.ts` |
| `fixtures/synthetic/` | Made-up data in the same format, so the app runs without the match data |
| `research/` | Scripts that extract rounds from the match data and test predictions |
| `scripts/` | `check_no_data.py`, which stops match data from being committed, and `check_types.py`, which checks the app's JSON against its TypeScript types |
| `tests/` | Tests, using made-up data only |
| `docs/` | Plan, data notes, findings and prompts |
| `.githooks/` | Pre-commit hook that runs the data check |

Working files made from the match data go in `.data/`, which git ignores.

## Run it

Needs Python 3.11+. The tests run without the match data; the pipeline and the research scripts need it.

```
git clone https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git   # next to this folder
cd scouting-brief
git config core.hooksPath .githooks
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS or Linux
pip install -r requirements.txt
python -m pytest
python scripts/check_no_data.py --all   # checks that no match data is tracked by git
```

If the match data is somewhere else, set `STL_DATA_DIR` to its folder.

### Pipeline

```
python -m pipeline 6    # quick try on the 6 largest files
python -m pipeline      # all matches, a few minutes on 8 cores
```

It writes one file per match to `.data/clean/`, skips matches it has already done, and starts over if the pipeline code or the lookup tables change. At the end it lists every round it left out and why, and checks the totals against the official scores and `docs/FINDINGS.md`. It exits with an error if anything does not match.

To use the rounds from Python: `from pipeline.store import read_rounds`. The fields are described in `pipeline/schema.py`.

### Engine

```
python -m pipeline.engine    # about 10 seconds, run the pipeline first
```

It chooses the verdict cut-offs on the earlier half of the matches, scores them once on the later half, and then judges every team. It writes `settings.json`, `proof.json` and `tendencies.json` to `.data/engine/`, and exits with an error if the hold-out results differ from `docs/FINDINGS.md`.

| Verdict | Meaning |
| --- | --- |
| Prepare | Similar habits repeated in at least 3 of 4 next matches in the earlier half, and in about 7 of 10 in the later half |
| Watch | A noticeable gap that may or may not repeat |
| Ignore | Close to the league average, or not much better than luck |
| Not enough data | Fewer than 20 rounds of the team, or too few league rounds on that map |

Timing (first kill, plant) is listed as context, with no verdict.

### App data

```
python -m pipeline.export                       # about 15 seconds, run the pipeline first
python -m pipeline.export.synthetic             # recreates the made-up files, no match data needed
cd web && npm install && cd ..                  # once, for the TypeScript compiler
python scripts/check_types.py                   # checks the made-up files against the types
python scripts/check_types.py web/public/data   # checks the real ones
```

The first command writes to `web/public/data/`, which git ignores:

| File | What is in it |
| --- | --- |
| `index.json` | Teams, maps and measures to choose from, and an example opponent for first-time visitors |
| `teams/{id}.json` | One team's tendencies, up to 8 rounds to review for each, Operator counts and map cells |
| `maps/{map}.json` | The same counts and cells for the whole league, to compare with |
| `proof.json` | The cut-offs and how the verdicts did on later matches |

Map cells are 20 m squares with a count. The files hold no exact positions and no player names. `web/src/data/types.ts` explains every field.

### App

Needs Node 20.19+. It runs on the made-up data, so the match data is not needed.

To see a large gap being downgraded, press "Show me an example" on the first screen. It opens Spare Buttons on Lanternfall. Its Operator use on defence looks far from the average over a few rounds, but the verdict is Ignore.

```
cd web
npm install
npm run dev          # opens on the made-up data
npm test             # tests, on the made-up data
npm run build        # typecheck, then build to dist/synthetic/
```

With the match data, run `python -m pipeline.export` first, then:

```
npm run dev:real     # the same app on public/data/
npm run test:real    # compares the screen with the files, for every opponent and map
npm run build:real   # builds to dist/real/
```

`dist/real/` contains the exported match data. Git ignores it. Do not upload it anywhere without a password that also covers the data files. The other commands never read `public/data/`.

Cards are ordered by verdict, then by the expected gap divided by the smallest gap worth a coach's time. That is what makes Operator use (a share) and abilities (a count) comparable.

Below the cards are two sections drawn on plain grids of 20 m squares, with no Riot assets:

- **Operator profile:** how often the team holds an Operator on a full buy, per side, and how many Operator kills came from each square. These are counts, with no verdict.
- **Early utility map:** the team's share of early abilities used from each square, minus the league's share. It describes past rounds and is not a forecast, so it has no verdict. The comparison is hidden where the card says "Not enough data".

A few recorded positions are far outside the map. The grid keeps the largest group of touching squares and says how many events it leaves out. It is not lined up with the in-game minimap.

The first screen explains the tool in three steps until you hide it, which the browser remembers. "How to read this" in the menu explains the cards and the terms at any time.

Each card with a verdict also says how often verdicts of that kind repeated in the hold-out test, next to what luck would give.

The app has two more views:

- **One-page brief:** the tendencies to prepare for or watch, with their numbers, ways to respond and 2 or 3 rounds to review. Print it, save it as PDF, or download or copy it as Markdown.
- **Can you trust it?** The hold-out test from `proof.json`: how often each verdict repeated, next to what luck would give, and whether Prepare reached its target.

The ways to respond are fixed texts in `web/src/lib/responses.ts`. They are general ideas with an assumption and a risk each, and were not tested on the data. Tendencies marked Ignore or "Not enough data" get none.

A brief made with the real data contains licensed match data. The Markdown says so in its second line, and `check_no_data.py` blocks committing it, as well as any PDF.

### Research scripts

```
python research/extract.py 6    # quick try on the 6 largest files
python research/extract.py      # all matches, about 4 minutes on 8 cores, 13 on 2 (estimate)
python research/baselines.py    # run before the ones below
python research/holdout.py
python research/utility.py
python research/pooling.py
python research/timing.py
```

`extract.py` skips matches it has already done. If a file fails, it is not saved, and the next run tries it again.

## Licence and credits

The code is under the MIT licence. The match data is not included and is not covered by it: it belongs to its owners and may only be used under the [hackathon data licence](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md).

Match data is provided by GRID.

This project isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
