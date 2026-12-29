# Brain 01.10: plan, fixed before the main panel exists

Question: does a second checker of another mechanism (B) reduce the harm that a wrong verifier does to a right lesson, compared with a second call that shares the first one's error, at the same four calls? A gate study. Replies are **simulated by a channel model on real checker outputs**; all checkers share one generator and one vocabulary. Nothing here is an independent second origin; the real-origin gate is NOT_TESTED whatever the numbers say.

## Units and panel
24 slot pairs of `lib/ALLOCATION.json` (lane v110, main), three separate episodes each (clean, mixed, double-fault), 24 plain stories and 48 targets (36 with, 12 without an answer) per episode, salt `p01/v110/main`. Reader 21101, readout B. Nine slots make all blocks: the effective number of units is 9, not 24. Pair overlap with other lanes and earlier studies is declared. Nothing is replaced or added after the freeze.
The substrate and the rule for lessons differ from the kit and from the accepted design; the full text and its reason are in CORRECTIONS.md ("The changed design"), written before any policy result existed.

## Which pairs can fill at all (information only)

Measured on true links under the development salt, before the freeze, without any reading or outcome (`yield.json`). First design: disjoint engineered story pairs found in a pool of 8,000 stories, counted up to 6; an episode set needs 3. Frozen design: filled out of 6 plain pseudo-episodes of 24 stories. No pair is swapped or dropped because of this table.
**This study speaks only about slot pairs that can fill. It says nothing about pairs whose slots rarely occur, above all those with slot 2 and most with slot 1.**

| Pair | Set | First design, pairs found | Clean | Mixed | Double-fault |
|---|---|---:|---:|---:|---:|
| 0, 1 | main | 0 | 1/6 | 1/6 | 1/6 |
| 0, 2 | main | 0 | 0/6 | 0/6 | 1/6 |
| 0, 4 | main | 0 | 4/6 | 5/6 | 5/6 |
| 0, 5 | main | 6 | 5/6 | 5/6 | 5/6 |
| 0, 6 | main | 6 | 5/6 | 5/6 | 4/6 |
| 0, 9 | main | 6 | 5/6 | 5/6 | 5/6 |
| 1, 2 | main | 0 | 0/6 | 0/6 | 0/6 |
| 1, 3 | main | 0 | 2/6 | 2/6 | 2/6 |
| 1, 4 | main | 0 | 2/6 | 2/6 | 2/6 |
| 1, 7 | main | 6 | 2/6 | 2/6 | 2/6 |
| 1, 9 | main | 0 | 1/6 | 1/6 | 1/6 |
| 2, 4 | main | 0 | 0/6 | 2/6 | 2/6 |
| 2, 6 | main | 6 | 0/6 | 0/6 | 0/6 |
| 2, 7 | main | 0 | 0/6 | 0/6 | 0/6 |
| 2, 9 | main | 0 | 0/6 | 0/6 | 0/6 |
| 3, 4 | main | 0 | 5/6 | 5/6 | 5/6 |
| 3, 5 | main | 6 | 6/6 | 6/6 | 5/6 |
| 3, 7 | main | 0 | 5/6 | 5/6 | 4/6 |
| 3, 9 | main | 0 | 5/6 | 5/6 | 5/6 |
| 4, 5 | main | 6 | 5/6 | 6/6 | 6/6 |
| 4, 6 | main | 6 | 5/6 | 6/6 | 5/6 |
| 5, 6 | main | 6 | 6/6 | 5/6 | 5/6 |
| 5, 9 | main | 6 | 5/6 | 5/6 | 4/6 |
| 6, 7 | main | 0 | 5/6 | 6/6 | 5/6 |
| 1, 5 | dev | 0 | 2/6 | 2/6 | 1/6 |
| 1, 6 | dev | 0 | 2/6 | 3/6 | 3/6 |
| 2, 3 | dev | 0 | 0/6 | 0/6 | 0/6 |
| 2, 5 | dev | 0 | 0/6 | 0/6 | 0/6 |
| 4, 7 | dev | 0 | 4/6 | 4/6 | 4/6 |
| 4, 9 | dev | 6 | 4/6 | 4/6 | 4/6 |
| 0, 3 | left | 6 | 5/6 | 5/6 | 5/6 |
| 0, 7 | left | 0 | 4/6 | 4/6 | 4/6 |
| 3, 6 | left | 6 | 6/6 | 6/6 | 0/6 |
| 5, 7 | left | 0 | 5/6 | 4/6 | 3/6 |
| 6, 9 | left | 0 | 5/6 | 5/6 | 4/6 |
| 7, 9 | left | 0 | 4/6 | 4/6 | 4/6 |

Main pairs together: first design 10 of 24 pairs; frozen design clean 74, mixed 79, double-fault 74 of 144 pseudo-episodes. In the real first development panel 1 of 6 pairs filled.

If the development test below fails there is no second change of design: the main run is done once as FEASIBILITY_ONLY.

## Locked before any reply
For each world of the menu up to six lessons on 2 to 4 families, for each lesson two probes of two other families (`pair19.choose_pair`) and two more for the cost row (`pair19.first`). `reply_v110.py` refuses without the lock.

## Channel
Index 0 is a checker's ordinary reply, 1 to 8 one false complete world for the whole lesson. Law `coupling.law(8, p, rho)`, p in {0, .05, .20}, rho in {0, .5, 1}, plus "both always in the same false world". Only two equal definite replies count. Exact enumeration, rationals, no sampling. The primary contrast uses the same pair of checkers (A and B) and the same honest replies in both arms; only the law differs.

## Endpoints
H = (new wrong + new unsupported + right to open; right to wrong once) / 48 against the protected lesson, policy W.
Primary: D = E[H | rho 1] - E[H | rho 0] on clean lessons, per block, mean over the blocks that have a clean lesson. Also reported with absent blocks as zero over 24.
Gate, all needed: D of .03 or more, block-bootstrap lower bound above 0 (104729, 10,000 draws), leave-best-block-out above 0, mixed utility loss not above .01, double-fault harm not greater, coverage decline not above .02.
A slot bootstrap and leave-one-slot-out decide the word "fragile".

## Rows and words
- p = .05: **FEASIBILITY_ONLY** in advance. The largest D it could show is in `feasibility.json` ("bound"); the kit's threshold of .03 is not changed.
- p = .20: planned as the powered row, but the development test below failed: **FEASIBILITY_ONLY** as well. KINTYPE no row can earn SIGNAL_FOR_REPLICATION in this run; the gate conditions are still computed and shown as description.
- Words: SIGNAL_FOR_REPLICATION (simulated) when every gate condition holds on a powered row; INCONCLUSIVE when fewer than 8 blocks are structurally informative; NO_GAIN_SHOWN otherwise; FEASIBILITY_ONLY for a row declared KINTYPE.
- Policies R, E+, D, W2, HOLD, the cost rows (two calls; four probes with one call each) and rho = .5 are secondary and decide nothing. HOLD: nothing of the lesson is served on DISPUTED, on CONFLICT, or when the two checkers give different definite replies to one probe.

## Development result (dev2, six other pairs)
18 episodes, 1,296 stories. Lessons: clean 1, mixed 2, double-fault 3 of 6 each; 5 of 6 lessons have two lawful probes. In one clean episode every locked receipt set of the true world contained a misread story.
Requirements and results:
- 8 or more informative blocks projected: 4 of 24. **Failed.**
- 3 or more informative development blocks: 1. **Failed.**
- Power .80 at .03: unknown, one block has no variance. **Failed.** (The entry `power_at_03_with_absent_as_zero` in feasibility.json is one value among five zeros and means nothing.)
- Bound: mean harm under a shared false world 0.3516, KINTYPE at most 0.0175 at p = .05 and 0.0686 at p = .20. One block only.
Decision, fixed now: **the whole lane is a feasibility pilot.** The main run is done once on all 24 allocated pairs. From the true-link table about 12 clean blocks are expected before misreading; whatever fills is reported, nothing is added.
Checker B gave the same word as the family relation on all 9,180 pairs of the development panel. KINTYPE B has no observed error there and P(B wrong | A wrong) is expected to stay unidentified on the B side.

## Other parts, reported apart and never pooled
- Prevalence: 12 plain episodes on the first six main pairs, truthful replies, lesson by the `split` rule.
- Observed errors: 1,200 unfiltered stories, A, A2, B against the family relation. No error means "unidentified", not zero.
- Store: up to three jobs per clean and mixed lesson; protected scope never written after learning.
- Misread or bad rule: contradicted truthful checks, links by margin, reader 23509 as a second view.
- Bridge: 12 cases on two trusted invented programs.
- Durable writes: `durable_ok` must be false for every receipt set of this programme.

## Fixed files
`v110/code/*.py`, this plan, `config.json`, `feasibility.json`, `lib/scorer2.py` and the whole frozen library: `FROZEN.json`.
