# How this project was built with JetBrains tools and AI

Fill this in as you go, with real prompts and results. Leave out match data.

## Setup

- JetBrains tools used:
- AI agents used, and where they ran:

## Log

### 2026-12-25 to 2026-12-26: setup check and data fixes

- **Goal:** Check that the setup and the research results can be trusted before building the pipeline.
- **Prompt:** (shortened)
  > Read CLAUDE.md and everything in docs/. Check that Python, Node, git hooks and STL_DATA_DIR work. Run the tests and `python research/extract.py 6`. Tell me what is broken or unclear. Don't build anything yet.

  > Fix the problems from your setup check before we build the pipeline. Plan first. [...] List the 24 maps with score differences and show how you counted. A separate check found only 3 after fix 1 [...] If you agree, recover the winner from the next round's score where possible. [...] Run all tests, then show me the changes before committing.
- **What the agent did:**
  - Its setup check found that 47 valid maps were being dropped, because bench players were counted as players.
  - It also reported 24 maps that did not match the official score. A separate check in a Claude chat corrected this: only 3 maps had a missing winner. The agent had counted void rounds, which never count in the score.
  - Following that up showed why the winners were missing: some wins were being written onto the previous round. Three other rounds had the wrong winner because of it.
  - Checking the round numbers then showed that the second pistol round is not always round 13. In 11 maps it is round 14 or 15.
  - After the fixes, all 1,983 maps (40,595 rounds) match the official scores. It also added a hold-out test for timing, a stricter leak checker and more tests.
- **What I changed or rejected, and why:**
  - I asked for a hold-out test that predicts first-kill time and plant time as numbers, and made timing context only, with no verdict.
  - I asked for extra safety checks against committing match data.
  - I asked for help keeping this log.
- **JetBrains feature that helped:** I used PyCharm as my editor. No specific feature to point to for this session.
- **Commit:** "Fix dropped maps, round winners and pistol rounds" on `fix/setup-check`

### 2026-12-26: pipeline

- **Goal:** Turn the match files into clean, typed round records that the rest of the tool can rely on.
- **Prompt:**
  > Plan, then build `pipeline/`: turn the match files into clean, typed round records in `.data/`. Use research/extract.py and research/load.py as the reference for logic. Cover every trap in docs/DATA.md with a test on made-up data. Compare total rounds and maps with docs/FINDINGS.md.
- **What the agent did:**
  - Counted event types across all matches before designing. That showed traps we had not written down: kills, casts and plants can be rolled back, some plants are credited only to the team, and 1,608 plants come after the round was already won.
  - Built the `pipeline/` package and its tests on made-up matches. It then broke 22 rules on purpose, one at a time. Two were not caught at first, so it tightened those tests until all 22 were.
  - Compared every round with the research output: 40,595 rounds and 1,983 maps, with the same winners, sides, players and kill counts, and no map that differs from the official score.
  - That comparison also exposed a mistake of its own: no round was marked as awarded without play, because the made-up test did not match how the real feed times those events. It fixed the code and the test.
- **What I changed or rejected, and why:** (Henil to fill in)
- **JetBrains feature that helped:** (Henil to fill in)
- **Commit:** "Add pipeline for clean round records" on `feat/pipeline`
