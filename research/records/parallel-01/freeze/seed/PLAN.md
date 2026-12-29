# Seed Brain 01 r2: plan, fixed before the main panel is generated

Label of the main run: **FEASIBILITY_ONLY** (from `feasibility.json`, rule in SEED.md A4).

## Question
Does the graph's joint choice of two example stories (`pair`) serve more right answers on unseen families than the split choice (`split`) at the same two calls?

## Fixed before generation
- Panels: 24 blocks (slot pairs of `lib/ALLOCATION.json`), two episodes each, 24 donors and 48 targets (36 with an answer, 12 without). Out-of-menu: the six leftover pairs, 12 episodes. Build: 24 episodes on the 24 pairs. Validation: 144 targets.
- Arms, pools, salts, length laws, reply semantics, points, bootstrap and decision constants: `config.json`.
- Pools: positions 0, 2, ..., 22 and 1, 3, ..., 23. Both questions are locked before any reply, except in the diagnostic arms `adaptive2` and `own_choice`.
- Gate: two different families, positive proof (`policy.resolve`, checked against `core17.gate`).
- Primary: `pair` minus `split`, route 21101-B, readout of route B, 96 targets per block, integer sums over 24 blocks. Three computations: `compare.py`, `lib/exact.py`, `lib/scorer2.py`. The bootstrap conventions were given to the author of scorer2, KINTYPE only its code is independent.
- Secondary, no decision: the other arms, route 22307-B, safety slices, chain-disjoint slice, out-of-menu, store behaviour.

## Decision words
- SIGNAL_FOR_REPLICATION: mean of at least 3/100, block interval lower bound above 0, mean without the best block above 0, coverage not lower, feasibility conditions 1 and 2 passed. ", fragile" is added unless the slot interval lower bound and all nine leave-one-slot-out means are above 0.
- REGRESSION: block interval upper bound below 0.
- INCONCLUSIVE: fewer than 8 blocks with different locked questions.
- NO_GAIN_SHOWN: otherwise.
- Safety is separate: any move from right to wrong or open, open to wrong, or quiet to unsupported blocks deployment.

## Order
Freeze; generate main and out-of-menu; read; lock; recheck with 0 differences; only then replies; gate; tables; store; scores; diagnosis. Part B uses `split`, fixed here before any main outcome is seen; its four views are hashed at every checkpoint before validation references are opened. Part C is an audit and is finished.

## Failures
Everything is run once. A crashed step resumes from its last shard. No episode is replaced, no arm dropped, no code changed after the freeze. A defect found later is reported with the frozen result beside any corrected one.

## Known limits
Synthetic kinship stories, one reader architecture, one author of the generator. Chains of 01.9 and of P01 panels are not excluded (`lib/CORRECTIONS.md`); overlap is measured. Dev pairs may share slots with main pairs.

## Order of generation between lanes
Panels are generated in this order: seed dev, v110 dev, coll dev, v110 dev2, seed main, seed out-of-menu, seed build, seed validation, then the rest as designed. The second v110 dev panel was added by the coordinator before this freeze, because the first filled 1 of 6 blocks. Seed main is not generated before v110 dev2 exists.

## Why the label is FEASIBILITY_ONLY
Route 21101-B, from `feasibility.json`: projected informative blocks 28/3 of 24 (8 needed: passed). Simulated power 10000/10000 at +.03 and 1149/2000 at +.018. Only 1 of the 6 new development blocks is informative; `feasible_seed.py` calls the power unknown below 3, KINTYPE condition 2 is not passed.
The sentence in SEED.md ("fewer than 3 informative development blocks") can also be read as counting the 12 blocks of 01.9, which would give 7 and a confirmatory label. The stricter reading was in the code before any development outcome was seen and is kept. Consequence: SIGNAL_FOR_REPLICATION cannot be given by this run; the main run is executed once in full and its numbers are reported under this label. The permitted single change of the design was not used.
