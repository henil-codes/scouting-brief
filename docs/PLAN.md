# Plan

## Problem

Coaches have little time before a match. A pattern seen over a few rounds often looks strong and then fades, so preparing for it wastes that time. Existing tools show patterns. This one says which to trust. Coach demand is not confirmed yet.

## Must have

1. **Tendency cards:** raw gap, expected gap next match, sample size, verdict (including "Not enough data").
2. **Proof page:** the hold-out test, so judges can see why verdicts can be trusted.
3. **Rounds to review:** 3-8 rounds per tendency, with map, round number and time in the round.
4. **Operator profile:** how often a team holds one on full buys, by side, and where its Operator kills happen.
5. **Early utility map:** grouped cast positions in the first 20 seconds, compared with the league.
6. **Response options:** 2-3 hand-written options per tendency type, each with an assumption and a risk.
7. **One-page brief:** Markdown export and browser print.

Only if ahead of schedule: self-scouting, AI-written summary with a template fallback.

## Architecture

```
starter repo -> pipeline (Python) -> .data/ -> totals as JSON -> web/public/data/ -> React app
                                     fixtures/synthetic/ ------------------------^
```

The app's JSON holds rates, counts, grouped map cells and round references. It holds no raw events or exact positions.

## Verdicts

- States: Prepare, Watch, Ignore, and **Not enough data**.
- **Not enough data** means there is too little evidence to give any verdict, for example a map with few recorded rounds. It is not the same as Ignore, which says we looked and expect the habit to fade. Show the sample size and no expected gap. Choose the minimum on earlier matches, like the other cut-offs. Summit needs this today: 65 rounds in the whole data set.
- Start with Operator use and early ability use. They are the habits that predicted the next match best.
- Timing (first kill, plant) is context only: show it with its sample size, but give it no verdict. See `FINDINGS.md`.

- Expected rate = (team hits + K x league rate) / (team rounds + K). K controls how strongly small samples are pulled to the league average.
- Choose K per measure on earlier matches and score it on later ones.
- Choose the Prepare / Watch / Ignore / Not enough data cut-offs the same way. Do not pick them by eye.
- Warn when the roster has changed or the evidence is old.

## Schedule

| Dates | Work | Done when |
| --- | --- | --- |
| Dec 26-28 | Pipeline and made-up test data | One command turns the data into clean round records, tests pass |
| Dec 29-31 | Engine | Verdicts and hold-out results reproduce `FINDINGS.md`. Office hours Dec 30 |
| Jan 1-4 | Interface | Cards, rounds, Operator profile and utility map work for one opponent |
| Jan 5-6 | Brief and proof page | Full flow works. No new features after this |
| Jan 7-8 | Release | Protected demo, README, write-up, notices |
| Jan 9-10 | Video | Under 3 minutes: one tendency downgraded, one confirmed |
| Jan 11 | Submit | Every link tested in a private window |

## Submission checklist

- [ ] Public repo, MIT licence visible in the About section
- [ ] `.idea` and any `.air` or `.junie` folder committed, checked for keys and data
- [ ] Demo works with the login given to judges, until judging ends (Feb 3, 2027). Password covers the data files too
- [ ] Public YouTube video under 3 minutes, no music or logos without permission
- [ ] Text description and methodology write-up
- [ ] `AI_SHOWCASE.md` link for the bonus prize
- [ ] Riot notice and GRID credit in the app and README

## Answers from Cloud9

Received by Henil on the hackathon Discord, by 29 Dec 2026.

| Question | Answer | What we do |
| --- | --- | --- |
| May a public site show totals and grouped heatmaps, or only a judge login? | "Yes" | The answer does not say which, and our files also hold round references. So the public site uses made-up data only, and the real data stays behind the judge login. |
| May the finished app send totals to an AI service? | Yes, with zero data retention and no training on the data | No AI in the app. A summary would add little to a one-page brief, and it would need a server to protect the key. |
| Is pre-match scouting with this data acceptable, given Riot's VALORANT policy? | Yes for pro teams, not for the general public. Not legal advice: we stay responsible for following Riot's terms. | The app and README say it is for professional teams. |
