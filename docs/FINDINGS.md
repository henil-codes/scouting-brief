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

## The engine: verdicts tested on later matches

`python -m pipeline.engine`. Everything is chosen on the earlier 408 matches and scored once on the later 409.

It reproduces the research predictions. The blend here uses the same map only, so timing gains are smaller than in the table above, which also uses other maps.

| Measure | Side | K | Raw past average | Blended | Rounds scored |
| --- | --- | --- | --- | --- | --- |
| Operator on a full buy | Attack | 20 | +3.3% | +7.7% | 11,994 |
| Operator on a full buy | Defence | 20 | -5.3% | +2.3% | 11,313 |
| Early abilities | Attack | 20 | -0.7% | +2.4% | 16,467 |
| Early abilities | Defence | 20 | -2.1% | +1.6% | 16,445 |
| Time of first kill | Attack | 40 | -3.4% | +0.3% | 16,459 |
| Time of first kill | Defence | 40 | -3.0% | +0.6% | 16,439 |
| Time of plant | Attack | 20 | -6.6% | +0.4% | 11,413 |

**Judgements** (ours, not from the data): a raw gap is noticeable from 10 points for Operator use and 0.5 abilities per round. Prepare should repeat at least 75% of the time. Ignore repeats at most 10 points more often than luck.

**Chosen from the earlier matches:**

- Not enough data: under 20 rounds. Below that, a team's own record was a worse guess than the league average.
- Prepare, by expected gap: from 0.55 abilities on attack, 0.40 on defence, 12 points for a defending Operator. Attacking Operator use never reached 75%, so it is Watch at most.
- Ignore, by expected gap: under 0.45 abilities on attack, 0.35 on defence. No cut-off was needed for Operator use beyond the noticeable size.

**Result on the later matches.** "Repeated" means the team was on the same side of the league average again. "By luck" is how often any team lands on that side, which is not always half.

| Measure | Verdict | Cases | Repeated (likely range) | By luck | Raw gap | Expected | Next match |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Early abilities, attack | Prepare | 466 | 71% (67-75) | 49% | 1.38 | 0.96 | 0.88 |
| | Watch | 87 | 56% (46-66) | 50% | 0.74 | 0.49 | 0.24 |
| | Ignore | 604 | 54% (51-58) | 50% | 0.29 | 0.20 | 0.18 |
| Early abilities, defence | Prepare | 462 | 69% (64-73) | 51% | 0.92 | 0.64 | 0.44 |
| | Watch | 43 | 67% (52-80) | 49% | 0.62 | 0.37 | 0.32 |
| | Ignore | 661 | 59% (55-62) | 51% | 0.25 | 0.17 | 0.15 |
| Defending Operator | Prepare | 217 | 68% (62-75) | 49% | 27 pts | 18 pts | 12 pts |
| | Watch | 283 | 57% (51-63) | 50% | 14 pts | 9 pts | 5 pts |
| | Ignore | 399 | 56% (52-60) | 50% | 5 pts | 4 pts | 2 pts |
| Attacking Operator | Watch | 153 | 58% (50-65) | 34% | 23 pts | 15 pts | 15 pts |
| | Ignore | 796 | 65% (62-68) | 59% | 4 pts | 3 pts | 1 pt |

- **Prepare missed its 75% target.** It repeated in 68-71% of later cases. Say "about 7 in 10", not "3 in 4".
- Prepare repeated in 69.5% of 1,145 cases. Believing every noticeable raw gap gave 64.7% of 3,114.
- Expected gaps were a little too large on the later matches, most of all on defence. One likely reason is that the league changed: attacking Operator use went from 4.8% to 9.8% of full buys, but the league average here covers all past matches equally.
- The defending Operator cut-off is the least certain. With an 80% target there would be none.
- The later matches have now been used. Any change to the rule needs new matches for a fair test, or a new split inside the earlier half.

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
- Operator use and early abilities were picked for verdicts from research that had already seen the later matches, so their results may be slightly flattering.
