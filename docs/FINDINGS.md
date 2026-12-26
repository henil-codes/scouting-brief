# Findings

40,595 valid rounds, 1,983 maps. For every map, the rounds won by each team match the official score. Every prediction test used only earlier matches. Reproduce with the scripts in `research/`.

## Large gaps in small samples shrink

Cases where a team looked 20+ points from the league average on a map and side:

| Past rounds or events | Gap claimed | Gap next match | Vanished or reversed |
| --- | --- | --- | --- |
| 8-14 | 29 points | 6 points | 39% |
| 15-29 | 28 points | 9 points | 34% |
| 30-59 | 26 points | 12 points | 30% |

- Half of team, map and side combinations have 26 rounds or fewer.
- A team's raw past rate predicted worse than the league average on 10 of 11 measures.
- The blended rate matched or beat the league average on all 11. Gains are modest: 8-10% for attacking Operator use, 2-3% for defending, under 2% for most others.
- Utility placement (20 m cells, first 20 s): raw 1.9% worse than the league pattern, blended 1.8% better.
- Adding a team's habits from its other maps helps slightly on most measures.

## What repeats

Agreement between a team's alternate maps (1.0 = perfectly consistent):

| Habit | Attack | Defence |
| --- | --- | --- |
| Time of first kill | 0.80 | 0.76 |
| Abilities used in first 20 s | 0.81 | 0.76 |
| Operator held on a full buy | 0.76 | 0.68 |
| Time of plant | 0.72 | - |
| Winning the first kill | 0.31 | 0.29 |
| First death traded within 5 s | 0.23 | 0.25 |
| Post-plant result against expectation | 0.20 | 0.33 |

Team history added almost nothing for plant site (0.1%).

## Timing repeats, but barely helps predict the next match

`research/timing.py` predicts numbers instead of yes/no habits. Gain over the league average on the second half of matches, with the likely range in brackets. "Blended" here also uses the team's other maps.

| Measure | Side | Raw past average, per round | Blended, per round | Typical miss on a match average: league, then blended |
| --- | --- | --- | --- | --- |
| Early abilities (first 20 s) | Attack | -0.7% | +3.0% (2.1 to 4.0) | 1.21, then 1.11 casts |
| Early abilities (first 20 s) | Defence | -2.1% | +2.3% (1.3 to 3.3) | 0.83, then 0.76 casts |
| Time of first kill | Attack | -3.4% | +0.8% (0.3 to 1.4) | 5.60, then 5.40 s |
| Time of first kill | Defence | -3.0% | +0.8% (0.3 to 1.3) | 5.55, then 5.34 s |
| Time of plant | Attack | -6.6% | +1.0% (0.2 to 1.9) | 7.61, then 7.40 s |

- Timing gains are real but tiny: knowing the team improves the guess by about 0.2 seconds. A team's raw past timing is worse than the league average.
- A habit can be consistent over many maps and still not help, because one match has few rounds and timing varies a lot between them.
- So verdicts start with Operator use and early ability use. Timing is context only.

## League rates for sanity checks

| Situation | Rate |
| --- | --- |
| Round won after getting the first kill | 71.3% |
| Attack wins after planting | 71.3% |
| Attack wins a 5v5 post-plant | 65.0% |
| Pistol winner wins the next round | 86.4% |
| Defenders hold an Operator, both teams on full buys | 35.6% |

## Limits

- Mostly Game Changers data.
- Repeatability may partly reflect map choice, region and opponents.
- A full buy here means a team loadout of 18,000 or more. That cut-off is a judgement call.
- Verdict cut-offs have not been chosen or tested yet.
