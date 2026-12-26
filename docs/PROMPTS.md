# Prompts for Claude Code

Use one per session, in order. Commit after each. Start big steps in plan mode.

**1. Check the setup**
> Read CLAUDE.md and everything in docs/. Check that Python, Node, git hooks and STL_DATA_DIR work. Run the tests and `python research/extract.py 6`. Tell me what is broken or unclear. Don't build anything yet.

**2. Pipeline**
> Plan, then build `pipeline/`: turn the match files into clean, typed round records in `.data/`. Use research/extract.py and research/load.py as the reference for logic. Cover every trap in docs/DATA.md with a test on made-up data. Compare total rounds and maps with docs/FINDINGS.md.

**3. Engine**
> Plan, then build the tendency engine described under "Verdicts" in docs/PLAN.md. Start with Operator use and early ability use; timing is context only, with no verdict. Include the "Not enough data" state. Reproduce the hold-out results in docs/FINDINGS.md, then choose the verdict cut-offs on earlier matches and score them on later ones. Explain the result to me in plain words.

**4. App data**
> Define the JSON the app needs as TypeScript types and a matching Python export. Totals and grouped cells only, no exact positions. Create a synthetic version in fixtures/synthetic/ with invented names.

**5. Interface**
> Build the React app in `web/` on the synthetic data: choose opponent and map, ranked tendency cards, rounds to review. Then test it with the real local JSON.

**6. Operator profile and utility map**
> Add both. Draw the map from grouped positions on a plain grid. No Riot assets.

**7. Brief and proof page**
> Add response options, Markdown export, print view and the proof page. List the response options for me to review, since I need to judge whether they make sense in the game.

**8. Release check**
> Go through the submission checklist in docs/PLAN.md. Run `python scripts/check_no_data.py --all`, check the full git history for data files, and list anything missing.
