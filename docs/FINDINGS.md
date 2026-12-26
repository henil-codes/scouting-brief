# Findings

39,710 valid rounds, 1,936 maps. Every prediction test used only earlier matches. Reproduce with the scripts in `research/`.

## Large gaps in small samples shrink

Cases where a team looked 20+ points from the league average on a map and side:

| Past rounds or events | Gap claimed | Gap next match | Vanished or reversed |
| --- | --- | --- | --- |
| 8-14 | 29 points | 6.5 points | 39% |
| 15-29 | 28 points | 9 points | 33% |
| 30-59 | 26 points | 12 points | 30% |

- Half of team, map and side combinations have 25 rounds or fewer.
- A team's raw past rate predicted worse than the league average on 10 of 11 measures.
- The blended rate matched or beat the league average on all 11. Gains are modest: 8-10% for attacking Operator use, 2-3% for defending, under 2% for most others.
- Utility placement (20 m cells, first 20 s): raw 1.9% worse than the league pattern, blended 1.8% better.
- Adding a team's habits from its other maps helps slightly on most measures.

## What repeats

Agreement between a team's alternate maps (1.0 = perfectly consistent):

| Habit | Attack | Defence |
| --- | --- | --- |
| Time of first kill | 0.83 | 0.75 |
| Abilities used in first 20 s | 0.80 | 0.74 |
| Operator held on a full buy | 0.77 | 0.72 |
| Time of plant | 0.73 | - |
| Winning the first kill | 0.28 | 0.27 |
| First death traded within 5 s | 0.22 | 0.17 |
| Post-plant result against expectation | 0.15 | 0.32 |

Team history added almost nothing for plant site (0.1%).

## League rates for sanity checks

| Situation | Rate |
| --- | --- |
| Round won after getting the first kill | 71.3% |
| Attack wins after planting | 71.2% |
| Attack wins a 5v5 post-plant | 65.2% |
| Pistol winner wins the next round | 86.3% |
| Defenders hold an Operator, both teams on full buys | 35.7% |

## Limits

- Mostly Game Changers data.
- Repeatability may partly reflect map choice, region and opponents.
- A full buy here means a team loadout of 18,000 or more. That cut-off is a judgement call.
- Verdict cut-offs have not been chosen or tested yet.
