# Scouting brief

Tells VALORANT coaches which opponent tendencies are likely to repeat, and which are probably noise.

Built for Sky's The Limit 2026, the Cloud9 x JetBrains Hackathon, Category 1. Work in progress.

## Run it

Needs Python 3.11+ and Node 20+.

```
git clone https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git   # next to this folder
cd scouting-brief
git config core.hooksPath .githooks
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS or Linux
pip install -r requirements.txt
python -m pytest
```

If the match data is somewhere else, set `STL_DATA_DIR` to its folder.

### Research scripts

```
python research/extract.py      # all matches, about 6 minutes on 2 cores
python research/baselines.py    # run before the ones below
python research/holdout.py
python research/utility.py
python research/pooling.py
```

## Licence and credits

The code is under the MIT licence. The match data is not included and is not covered by it: it belongs to its owners and may only be used under the [hackathon data licence](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md).

Match data is provided by GRID.

This project isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
