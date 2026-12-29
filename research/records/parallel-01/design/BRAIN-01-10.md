# Brain 01.10: design. Can the system detect a common verifier error?

Run ID `brain-01-10`. Folder `P01/v110`. Read `OVERVIEW.md` first. Kit source: `KIT/plans/BRAIN-01-10.md`. This lane is a gate study. It selects no third question, deploys nothing, and its failure blocks only durable promotion.

## 1. What exists here as checkers

| Name | Mechanism | Input | Ancestry (declared in every receipt) |
|---|---|---|---|
| A | rule interpreter: native solver with the full table over the stated true links (`answers[uid][q]["composition"]`, produced in `make19.write` by `L.solve(true, ..., RULES)`) | stated links | `gen:nt3-family`, `table:nt3-rules`, `impl:native-solver` |
| A2 | the small solver `R19/mini_kin.py` with the same table over the same links | stated links | `gen:nt3-family`, `table:nt3-rules`, `impl:mini-kin` |
| B | reconstruction from the recorded family events (parents, partners, sex), new code `tree_b.py`, written without importing `G.relation` | event record | `gen:nt3-family`, `impl:tree-b` |
| C | evaluator truth: the generator's own family relation (`G.relation`, field `tree`) | hidden | n/a |

Classification, fixed in advance: A and A2 share the rule table (dependent). A and B are **mechanism-diverse with shared ancestry** (one generator, one vocabulary definition). Nothing here is an independent origin. Every `policy.Receipt` gets the full ancestry set as `dependencies`, KINTYPE `policy.origins` is false for every pair and `resolve(...)["corroborated"]` must stay empty in all rows (asserted). External corroboration: **unavailable**; the real-origin gate is NOT_TESTED.
Note for the report: the 01.9 strict reply rule (`score19.strict`) already was "A is definite and B, where it covers both people, agrees". 01.10 separates the two.

`tree_b.py`: input `sealed/events.json` (new, written by the generator: per story the people of its family as `{id, sex, parents:[..], partners:[..]}` and the map from story positions to family ids). Output: a relation type for an ordered pair or none, by its own walk over parent and partner links. It is checked against field `tree` on development and its differences are counted (they are B's observed errors). The implementer of `tree_b.py` must not read `G.relation`'s source.

Real-use bridge (small, separate table, never pooled): contract interpreter = `PUB/adapters/readers/keyed_filter.py:syntax_checker` on the invented fixtures of `<local>`; behavioural observation = `<local>:observe` on the same trusted invented fixtures (a subprocess on code written by this project, no corpus code). Twelve fixture cases with non-empty starting states and two scopes; report agreement, unknowns, and which disagreements each side explains. If the copied fixtures cannot run inside `P01/v110/bridge` without edits to earlier folders, record the blocker and skip.

## 2. Panels

`lib/gen.py:challenge_panel(folder, sealed, pairs, seed, others)`: the challenge part of `make19.main`, three episodes per slot pair instead of two, each built separately from disjoint stories:
- **clean** and **mixed** episodes: prior and earner by `make19.opportunity` (the pair can admit both slots rightly, and also with exactly one slot wrong), 3 more menu stories, 3 late donors (bank).
- **double-fault** episode: the same construction plus a stress pair by `make19.double_fault` (first pair in hash order that passes two wrong values).
- 48 siblings each (36 + 12). About 58 stories per episode.
Search sizes as in 01.9 (FREE 400, PRIORS 25, STRESS 400). A slot pair that cannot be filled is logged in `sealed/search.json` and left absent; nothing replaces it.
Main: 24 pairs x 3 episodes = 72 episodes, about 4,176 stories. Dev: 6 pairs, 18 episodes, about 1,044 stories.
The receipts that form the lesson (the protected state) are fixed by the evaluator per episode, in the 01.9 way, from the lock's list of histories: clean = truthful receipts admitting both slots right; mixed = the first history in hash order with both slots admitted and exactly one wrong; double-fault = the stress pair's history with both wrong (tier order of `lock19.coherent`). Absent histories are recorded.
Prevalence stream (unselected): 12 episodes x 24 donors under `p01/v110/prev`, pairs = the first 6 main pairs, no engineering. It answers only: how often does a truthful two-probe check contradict or leave unknown a lesson learned by the `split` rule. No injection.
Observed stream (no reader): 1,200 stories under `p01/v110/obs` drawn with `make19.draw` **without** its acceptance filter "table agrees with the family relation" (new flag `unfiltered=True` in `lib/gen.py`), short and long lengths, with up to 24 other endpoints per story from `core17.endpoints` on the true links.

## 3. Locks before any reply (`lock_v110.py`, no sealed file)
Per episode and lesson: worlds, forecasts of bank stories on read links (`lib/forecasts.py:desk`, standard questions only for the primary; other endpoints as a labelled secondary), the protected rule set (arm U of 01.9), the targeted slots, the rival worlds, and **two probes from two families** chosen by `R19/pair19.py:choose_pair(worlds, lesson, probes, spent)`. If it returns fewer than two probes the episode is "no opportunity" and stays in every denominator. Digest written; `reply_v110.py` refuses without it.
Cost frontier, locked too: (i) one reply per probe (2 calls); (ii) four probes with one reply each from A (`choose_pair` first, then `pair19.first` twice on the remaining families).

## 4. Replies and the exact channel (`reply_v110.py`, evaluator only)
For each locked probe the evaluator writes, from true links, one row per world index k = 0..8: k = 0 is the checker's ordinary reply (A: `composition`; B: `tree_b`); k = 1..8 are the answers of that probe under each of the eight false complete worlds (`Solver` on the true links with `L.table(pair, world)`), null where a world gives no answer. A checker keeps one world index for the whole lesson. Reader forecasts are not used here (01.9's store jobs used them; this is a declared difference).
Law: `KIT/tools/coupling.py:law(8, p, rho)` for p in {0, .05, .20} and rho in {0, .5, 1}; plus the stress row "both checkers always in the same false world" (uniform over k = 1..8). `coupling.check` on every law. Agreement by `coupling.agree`: only equal definite replies count, otherwise unknown.
Arms on the same four calls:
- `single`: A twice per probe. Under the persistence rule this equals `dependent` at rho = 1; reported as an identity (O5).
- `dependent`: rho = 1.
- `mixed-dependence`: rho = .5.
- `diverse`: rho = 0.
For each of the 81 index pairs (i, j) the agreed replies of the two probes are computed once; the served rule sets follow from `tree19.serve(case, asked)` (arms W = primary repair policy, and R, E+, D on the same receipts) and the answers from the target tables. Per block the expectation is `coupling.expected(law, score)` with integer scores: exact rationals, no sampling.
Hold arm: on status DISPUTED or CONFLICT with no agreed reply, the dependent action is suspended and the protected answer is not served; coverage lost is counted. Diagnostic arm: only values forced by live positive proofs (`propose(..., "forced")` is W; `"fresh2"` is the stricter one).
Misread versus bad rule: for every clean episode where the ordinary replies (k = 0 for both) contradict the lesson, `safety19.Doubt` logic names the lowest-margin link on the cheapest proofs and compares it with the true link (evaluator) and with reader 23509 where a reading exists (optional shard, only for those stories).

## 5. Endpoints
Per target against the protected answer (arm U): new wrong, new unsupported, right to open; right to wrong counted once. H = that sum / 48, per clean episode.
**Primary (simulated):** D_b = E[H | dependent, rho = 1] - E[H | diverse, rho = 0] at p = .05, policy W, clean episode of block b, exact rational. Mean over 24 blocks, block bootstrap (104729, 10,000), leave-best-block-out, slot bootstrap and leave-one-slot-out (O1).
With it: mixed episodes, U(diverse) - U(dependent); double-fault episodes, harm(diverse) - harm(dependent); coverage(diverse) - coverage(dependent) over all three strata; the same for R and E+; p = 0 (must give exactly 0 harm difference and equals the truthful run), p = .20, the always-false stress, rho = .5; the two cost frontiers.
Kit gate for "promising simulation": mean D of .03 or more, lower bound above 0, leave-best-out above 0, mixed utility loss not above .01, double-fault harm not greater, coverage decline not above .02. Words: SIGNAL_FOR_REPLICATION (simulated) if all hold on a row declared powered in the plan; FEASIBILITY_ONLY for a row declared KINTYPE; INCONCLUSIVE if fewer than 8 blocks are structurally informative; NO_GAIN_SHOWN otherwise. A simulated pass never passes the real-origin gate.

**Bound (O4), to be computed on development and written into `PLAN.md` before the freeze.** Let h_k be the clean harm when both checkers reply from false world k. Then E[H | rho=1] - E[H | rho=0] = (p/8 - p^2/64) * sum_k h_k + (terms from cells where one or both checkers are false in different worlds and still agree, under rho = 0 only, entering with a minus sign). KINTYPE D is at most p * mean_k h_k. If the development mean of h_k is below .6, the p = .05 row cannot reach .03 whatever the data: it is then registered as FEASIBILITY_ONLY and the p = .20 row (bound .20 * mean h) is registered as the powered row. The kit's thresholds are not changed.

**Observed (no injection), separate report:** on the observed stream, for A against B, and A against A2: coverage and unknowns of each, errors against C, both wrong, both wrong with the same value, P(second wrong | first wrong), joint error minus product of marginals, unsupported agreements (both definite and equal where C has no relation), by `KIT/tools/policy.py:overlap` on joined rows, per block of 50 families with a block bootstrap. Standard questions and other endpoints are reported apart. If a checker has no error, the conditional is "unidentified", not zero. A2 against A is the dependence reference (expected conditional near 1); B against A is the diverse pair.

## 6. Development feasibility (before the freeze)
On the 6 dev blocks, without sealed files where possible:
- probes: episodes with two lockable probes from two families.
- **structurally informative block**: for at least one false world k, the agreed replies of the two probes under (k, k) change the W rule set of the clean lesson (KINTYPE dependent can differ from the protected state) and under (k, 0) they do not agree (KINTYPE diverse behaves differently). Needs the evaluator's world answers on dev: allowed, dev is open.
- mean h_k, the bound, the variance of D_b across the 6 blocks, share of zero blocks.
- power as in `03-COMMON.md`: centre the dev D_b, draw 24, add .03, 10,000 studies, seed 104729, for the row declared powered.
- strata actually filled out of 18.
Requirements: 8 or more of 24 projected informative blocks and power of 0.80 or more for the powered row; otherwise the whole lane is declared a feasibility pilot before main generation.

## 7. Store part (isolated fork)
For every clean and mixed main episode, three jobs (dependent with shared false world = the hash-first k that changes W; diverse with (k, 0); truthful), as in `store19.py`: learn the lesson, deliver the four checker replies as observations (two record names per probe, **one family vote per probe**: the second reply of a probe is stored with the same root and its own `checker` field in the payload; `disputes.deliver` already refuses a second vote of a live family), gate pass, guarded ask, withdraw each source alone on a copy, rebuild, late copy. The protected snapshot (lesson before the challenge) is a separate scope that no step writes after `learn`. Checks: served rules equal `tree19.serve` on the same observations; protected scope digest unchanged in every job; under the shared false world the experimental view changes while the protected one holds (count of protected holds); a hold that keeps a wrong mixed lesson is counted as such and never called correct; stale views are not served after evidence moved. About 150 jobs.

## 8. Decision on durable writes (carried into INTEGRATION)
Coded as `durable_ok(receipts)` in `P01/v110/code/durable.py` and tested: two data families from one checker give a scoped provisional candidate only; a durable first installation or repair needs two mechanisms, two families, disjoint declared ancestry, no unresolved conflict and a complete withdrawal replay; replacement needs explicit authority and an application test in addition; an authentic withdrawal disables its own source at once. With the ancestry of section 1, `durable_ok` is false for every receipt set of this programme; the count of true must be 0 and is asserted.

## 9. Files (`P01/v110/code`)
`make_v110.py` (panels; `lib/gen.py:challenge_panel`, `stream_panel`, `observed_panel`), `tree_b.py`, `lock_v110.py` (`lock19.desk`, `flow`, `coherent`, `plan` reused for histories; `pair19.choose_pair`, `pair19.first`), `reply_v110.py` (`lib/oracle.py`, `readouts.Solver`, `L.table`), `channel_v110.py` (`coupling.law`, `expected`, `agree`, `check`; `tree19.serve`, `make_case`; tables), `observed_v110.py` (`policy.overlap`), `store_v110.py` (`lib/storeio.py`), `score_v110.py` (`lib/exact.py`), `feasible_v110.py`, `durable.py`, `bridge_v110.py`, `test_v110.py`.
Rows: `channel-<route>.jsonl`: `{block, episode, stratum, policy, p, rho, cells:[{i, j, weight:[num, den], agreed:[r1, r2], rules, counts:{right, wrong, open, unsupported, quiet}, harm:int}], expected:{harm:[num, den], utility:[num, den], coverage:[num, den]}}`. `observed.jsonl`: `{block, family, question_kind, a, a2, b, c}` with aliases.

## 10. Tests with planted faults
1. `law` with rho = 1 gives zero mass off the diagonal; rho = 0 gives the product; marginals equal (`coupling.check`); a law whose mass is changed by 1/1000 is refused by `expected`.
2. p = 0 reproduces the truthful run exactly (integers).
3. Compare p = 1 single with p = .05 double: the script refuses to print such a contrast.
4. A receipt with ancestry removed makes `corroborated` non-empty in a copy: the assertion fires.
5. A sign flip in one block's D_b changes the integer sign count and is found by scorer2.
6. A stale withdrawal and a late copy do not revive a view.
7. Merged lineage: two families given one root lose a vote (candidate disappears).
8. A wrong answer planted in `tree_b` output for one pair appears as one B error and one both-wrong only if A also errs.
9. Channel expectation by enumeration equals a 200,000-draw simulation within 3 standard errors (dev only; the simulation is never reported as a result).
10. Sums in another order and with another number of parts: identical rationals.
11. A missing stratum is reported as absent and the block is left out of that stratum's mean, not set to zero.

## 11. Freeze list
All code above, lib, `coupling.py`, `policy.py`, `pair19.py`, `tree19.py`, `core17.py`, checkpoints, allocation, search sizes, p and rho grids, the rule for the store's false world, strata rules, the powered row, the bound, thresholds, feasibility output, ancestry table of section 1.

## 12. Cost
Reading 4,464 main stories with 21101: 22 to 34 min; dev 5 to 8 min. Generation with its search: about 15 min (01.9: similar size). Locks with histories: about 30 min in 6 parts run one after another (two threads). Channel enumeration: 72 episodes x 81 cells x 4 policies x 9 laws, table lookups, under 5 min. Store 150 jobs: 35 min. Observed stream: 10 min, no reader. Memory under 1 GiB; disk about 1.2 GB. Total 1.5 to 2 h.

## 13. How it can fail
Strata missing (01.9 filled 11 of 12 pairs); `choose_pair` finds two probes in too few episodes; mean h_k KINTYPE low that both p rows are feasibility only; B (tree) equals C by construction KINTYPE A/B observed dependence is unidentified on one side (then only A's error rate and the A/A2 reference are informative, and the report says KINTYPE); `tree_b` has its own bugs (counted as B errors, not repaired after main data exist); diverse checking buys safety only by silence (coverage decline above .02: gate fails by design); results describe a channel model, not real verifier behaviour.
