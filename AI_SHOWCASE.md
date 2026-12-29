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
- **What I changed or rejected, and why:** There was no need to changes anything, the agent accurately did the job.
- **JetBrains feature that helped:** I used PyCharm as my editor. No specific feature to point to for this session.
- **Commit:** "Add pipeline for clean round records" on `feat/pipeline`

### 2026-12-26: tendency engine

- **Goal:** Give each opponent tendency a verdict (Prepare, Watch, Ignore or Not enough data), and test honestly how often the verdicts hold up.
- **Prompt:**
  > Plan, then build the tendency engine described under "Verdicts" in docs/PLAN.md. Start with Operator use and early ability use; timing is context only, with no verdict. Include the "Not enough data" state. Reproduce the hold-out results in docs/FINDINGS.md, then choose the verdict cut-offs on earlier matches and score them on later ones. Explain the result to me in plain words.
- **What the agent did:**
  - Rebuilt the predictions on the clean records. All seven match the research scripts exactly.
  - Chose the cut-offs on the earlier 408 matches only, then scored them once on the later 409. Prepare repeated 68-71% of the time. That is better than luck (about 50%) but short of the 75% target, and it reported the miss instead of adjusting the rule afterwards.
  - Found that "same side of the average again" is not a coin flip for rare habits, so every hit rate is shown next to what luck would give.
  - Found that attacking Operator use doubled between the two halves, which may explain part of the shortfall.
  - Wrote tests on made-up matches, including one that fails if later matches influence the cut-offs. It then broke 27 rules on purpose. Three were not caught at first: two needed new tests and one turned out to be code that did nothing, so it was removed.
- **What I changed or rejected, and why:** There was no need to changes anything, the agent accurately did the job. 
- **JetBrains feature that helped:** I used PyCharm as my editor. No specific feature to point to for this session.
- **Commit:** "Add tendency engine with tested verdicts" on `feat/engine`

### 2026-12-28: app data

- **Goal:** Fix the format of the files the app reads, before building the app, and have a made-up set that can be committed.
- **Prompt:**
  > Define the JSON the app needs as TypeScript types and a matching Python export. Totals and grouped cells only, no exact positions. Create a synthetic version in fixtures/synthetic/ with invented names.
- **What the agent did:**
  - Wrote the types in `web/src/data/types.ts` and the export in `pipeline/export/`. A script has the TypeScript compiler check the JSON files against the types, so the two sides cannot drift apart unnoticed.
  - Made the synthetic files by inventing teams and rounds and running them through the real engine, so the numbers fit together.
  - Compared the real export with the engine: all 7,629 tendencies are the same, the maps add up to 40,595 rounds, and the league's map cells equal the sum of the teams.
  - Broke 22 rules on purpose, one at a time. The first run looked perfect only because one test was already failing. After fixing that test, 21 were caught, and it added a test for the last one.
- **What I changed or rejected, and why:** There was no need to changes anything, the agent accurately did the job. 
- **JetBrains feature that helped:** I used PyCharm as my editor. No specific feature to point to for this session.
- **Commit:** "Add app data types, export and synthetic fixtures" on `feat/app-data`

### 2026-12-28: app interface

- **Goal:** Let a coach choose an opponent and a map, and see the ranked tendencies with rounds to review.
- **Prompt:**
  > Build the React app in `web/` on the synthetic data: choose opponent and map, ranked tendency cards, rounds to review. Then test it with the real local JSON.
- **What the agent did:**
  - Built the app on the made-up files. Only commands ending in `:real` read the match data, so a normal build cannot contain it.
  - Ranked the cards by verdict, then by expected gap compared with the smallest gap worth preparing for, because Operator use and abilities have different units.
  - Wrote a test that draws every opponent on every map and compares the screen with the files. It passes on the made-up data and on the real data: 160 opponents, 7,629 tendencies.
  - Checked the app in the browser, on a wide and a phone-sized screen and in the light and dark themes. That led to two fixes: weak contrast on the Prepare label in the dark theme, and map buttons that took too much room on a phone.
  - Broke 16 rules on purpose, one at a time. Three were not caught at first, so it added tests for them.
- **What I changed or rejected, and why:** There was no need to changes anything, the agent accurately did the job. 
- **JetBrains feature that helped:** Run widget (new Claude session), and in-built browser.
- **Commit:** "Add app with ranked tendency cards" on `feat/app`

### 2026-12-28: Operator profile and utility map

- **Goal:** Show how a team uses the Operator, and where it uses early abilities compared with the league, without any Riot assets.
- **Prompt:**
  > Add both. Draw the map from grouped positions on a plain grid. No Riot assets.
- **What the agent did:**
  - Added both sections from the grouped cells that were already exported, so the data format did not change.
  - Looked at the real cells first. A few positions were far outside the map, so the grid leaves them out and says how many.
  - Found that the largest difference on a map is typically 8.8 points with 20-39 rounds, but 4.5 with 100 or more. Much of what small samples show is chance, so the map gets no verdict, says so on screen, and hides the comparison where the card says "Not enough data".
  - Extended the test that draws every opponent on every map: all kills and abilities must be on the grid or counted as left out. It passes on the made-up and the real data.
  - Broke 15 rules on purpose, one at a time. Three were not caught at first, so it added checks for them.
- **What I changed or rejected, and why:** There was no need to changes anything, the agent accurately did the job. 
- **JetBrains feature that helped:** I used PyCharm as my editor. No specific feature to point to for this session.
- **Commit:** "Add Operator profile and early utility map" on `feat/operator-utility-map`

### 2026-12-28: responses, one-page brief and proof page

- **Goal:** Turn the verdicts into something a coach can take into a meeting, and show how far they can be trusted.
- **Prompt:**
  > Add response options, Markdown export, print view and the proof page. List the response options for me to review, since I need to judge whether they make sense in the game.
- **What the agent did:**
  - Wrote 2-3 response options for each of the 8 kinds of tendency, each with an assumption and a risk, and listed them for my review. They appear only for Prepare and Watch, and say that they are not tested on the data.
  - Built the screen, print and Markdown versions of the brief from the same text, so they cannot disagree.
  - Printed real briefs to PDF. Those with three or four tendencies ran to two pages, so it tightened the layout. After that, 24 of the fullest ones each fit on one page.
  - Built the proof page from `proof.json`. It says that Prepare missed its 75% target.
  - Made the leak checker block exported briefs and PDFs, because they contain match data.
  - Extended the test that draws every opponent on every map to the brief and the Markdown.
  - Broke 14 rules on purpose, one at a time. Four were not caught at first, so it added checks for them.
- **What I changed or rejected, and why:** There was no need to changes anything, the agent accurately did the job. 
- **JetBrains feature that helped:** I used PyCharm as my editor. No specific feature to point to for this session.
- **Commit:** "Add response options, one-page brief and proof page" on `feat/brief-proof`

### 2026-12-29: better made-up data

- **Goal:** Let people without access to the match data see the main idea: a gap that looks large but is not worth preparing for.
- **Prompt:** (shortened, from a conversation)
  > Do you recommend any changes we can make to improve?

  > sure, go ahead
- **What the agent did:**
  - Pointed out that the made-up data had no tendency marked "expected to fade", and that on its proof page believing every gap scored better than the verdicts.
  - Redesigned the made-up league: 38 teams instead of 8. Some have strong habits and play often. Most are close to the average and play little, so they can look unusual by chance.
  - Its first designs were fragile: on many random seeds the engine could not choose its cut-offs. It changed the design instead of searching for a lucky seed. The final one worked on all 8 seeds tried, and Prepare beat the raw gaps on each.
  - Used the first of those seeds that shows every kind of verdict, and wrote in the fixtures' README that this data is designed and proves nothing about the real tool.
  - Recorded Cloud9's answers in `docs/PLAN.md`.
- **What I changed or rejected, and why:** First time guide. Added made up data for the people without login and protected data for only judges for now, eventually for coaches, and professionals. 
- **JetBrains feature that helped:** I used PyCharm as my editor. No specific feature to point to for this session.
- **Commit:** (not committed yet) on `feat/demo-data`

### 2026-12-29: track record and first-time guide

- **Goal:** Make the tool easy to understand for someone who opens it for the first time.
- **Prompt:**
  > My idea was that some people will find our tool a bit complicated to address that can we guide them for the first time?

  > committed, go ahead with the track record and guide
- **What the agent did:**
  - Suggested a short welcome and an explained card instead of a pop-up tour, because the ideas are harder than the buttons.
  - Added the welcome, a "Show me an example" button, and a "How to read this" page that stays in the menu.
  - Let the export choose the example: an opponent with something to prepare for next to a large gap that is expected to fade. So the button also works on the real data, without naming a real team in the code.
  - Added a line to each card with a verdict: how often verdicts of that kind repeated in the test, next to luck.
  - Extended the test that draws every opponent on every map to check that line.
- **What I changed or rejected, and why:** Improved experience for the first time users. 
- **JetBrains feature that helped:** I used PyCharm as my editor. No specific feature to point to for this session.
- **Commit:** (not committed yet) on `feat/guide`
