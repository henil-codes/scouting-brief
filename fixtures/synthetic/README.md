# Synthetic data

Everything here is made up: teams, maps, events, rounds and numbers. Nothing comes from the match data.

It has the same layout as the real files in `web/public/data/`, described in `web/src/data/types.ts`. The invented rounds go through the real engine, so the numbers fit together. They say nothing about real teams, and `proof.json` here is not evidence that the verdicts work: the league was designed so that some habits last and others fade, and the random seed was chosen so that every kind of verdict appears. The real results are in `docs/FINDINGS.md`.

Do not edit the JSON by hand. Recreate it with `python -m pipeline.export.synthetic`.
