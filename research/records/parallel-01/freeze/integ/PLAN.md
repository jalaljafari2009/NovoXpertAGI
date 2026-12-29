# Integration 01: plan, fixed before the integration panel exists

Run `integ-01`, folder `P01/integ`. One block, two episodes, 96 stories, one hidden slot pair. It shows whether the parts of the lanes work as one chain on ordinary stories. It is a case study: no interval, no comparison of arms, no pass line, no claim about a population. Whatever the panel gives is reported, a count of 0 as 0.

Single-host simulation: sites are processes with their own stores on one machine. Origins are simulated. One generator, one rule table and one reader stand behind every reply, KINTYPE nothing is independent and nothing is corroborated. The packet tag is Collective's fixture HMAC. No agent and no generated text takes part.

## Order of work
1. Code, fixture, planted faults, six opened development blocks of the Seed lane. `feasibility.json`.
2. Freeze: `lib/freeze.py integ`.
3. On the coordinator's word (file `integ/GO`): `make_integ.py`, only after all panels in its list exist (last: `coll/comp`); then the reader; then `drive_integ.py all main`; then `verify_integ.py main`.

## The chain (one process per step; each writes one locked file)
| Step | Does | Fixed choice |
|---|---|---|
| explain | forecasts of all donors in the nine worlds; the first donor in order with two different definite answers; questions that separate the rivals and through which slots | position, no label |
| choose | value of all pairs before any reply; controller `pair` | `split` and `first` are comparators with calls counted apart; if every value is 0 nothing is asked |
| verify | sites A (even positions of episode 0) and B (odd) own the donors, compute the same forecasts and choices, ask, emit events; gate on a research fork; injected conflict; C prepares alternatives | details below |
| carry | courier takes the events to D, D combines and answers; separately a Seed-format snapshot is verified and answered from by a second guarded process | episode 1 targets, families disjoint |
| alone | teacher, A, B, C and the first courier have stopped; D answers; withdrawals, late copies, the alternative | below |
| scale | the same events in copies of Scale's stores of 1,000 and 10,000 records: index (C) against native (B) and a clean rebuild | up to 4 changed and 2 unchanged targets, by id order |
| risk | prior against candidate proof for each changed target, slots used, weakest read link, other least-cost labels | before any gold label is opened |
| score | gold opened; views candidate, held, refused; two scorers must agree | silence is never right |

- **Target**: first in id order among all 48 targets whose answer under D's view differs from the empty view. No label is used.
- **Injected conflict**: the `pair19.first` probe on an unspent story of episode 0, answered as in the hash-first false world that contradicts the lesson. Both checkers of 01.10 receive this reply. Labelled INJECTED. Expected: the experimental view may change, the protected view holds, `durable_ok` is false.
- **Alternative support**: for each admitted slot, the first donor of episode 1 in draw order whose forecast is one definite answer in all worlds still alive and votes for that slot. Only the one for the lowest slot used by the target is delivered. Its reply is a teacher call, counted under its own name.
- **Withdrawal**: A and B write the withdrawal notices before they stop; a new courier process carries them late. D's state must equal Collective's set reference after every delivery.
- **Serving**: `held` gives silence for each changed decision; `refused` keeps the prior answer.

## Milestone
Yes / no / not tested per item, computed in `score_integ.py`. "Correct trace through a different installation" means a different process and store on the same machine. Withdrawal is "yes" only if D equals the reference, Scale has no problem at either rung, and Scale's answer to the target returned to its empty answer wherever Scale had served the lesson. Independence: simulated. Reproduction by another party: not tested.

## Where the design could not be followed
1. Scale cannot express: `valid_until` (no clock), `compatible` and `votes` (carried, it cannot form the rule from them; the rule arrives as a finished lesson with its supports), the state `proposed` (its question code reads supported rules only, KINTYPE the candidate is `supported` in the copy of the store and nowhere else), `sequence` and `tag` (no place), proofs longer than 4 links, and the reason of an abstention. The table is `MAPPING` and `CANNOT` in `to_scale.py`. No evidence or withdrawal event is blocked. An unknown field stops the step with its name.
2. Scale composes all simple paths and calls two results a conflict; the native solver takes the cheapest proof. Agreement is counted per goal, disagreement is not a fault of the run and is reported.
3. `tree_b.py` of 01.10 is not used: in step 3 both checkers' replies are the injected one. Checker B would share the generator and the table anyway.
4. The site program of Collective is `node.py`, not `site.py`; the arms of 01.10 are in `steps_v110.py`, which uses its fixed scope name in a store of its own.
5. The scope receives more operations than the "about 60" of the design, because every known word rule and every read link of the goals is an operation.
6. The snapshot of step 4 is this run's candidate in Seed's format, not `seed-v1` itself. `seed-v1` is verified and opened once (`consume_integ.py strict`) and gives no rule to the chain.
7. The second process of step 4 runs `ask_integ.py`, a corrected copy of `seed/code/ask_seed.py` (CORRECTIONS 8).
8. The development chain uses the Seed panel only: the opened files of Collective do not hold every donor's reply.
9. In mode main the evaluator part of the driver opens `integ/sealed/main`, after the choice is locked for replies and after `risk` is locked for gold.

## Limits inherited from the lanes
01.10 and the Seed main are FEASIBILITY_ONLY. Checker B of 01.10 equals the family relation on all development pairs by construction. Scale's adapter adds a check of who may withdraw; the product has none. Scale's patch is against `bfa2da7`. Timings: one sample per phase beside other work, no latency claim.

## Faults that must be noticed
`test_integ.py`: planted wrong answer, swapped sides, missing and repeated row, sign flip, stale withdrawal, merged lineage, changed reply, other rule, changed snapshot or manifest, missing or empty Scale store, lost, unauthorized or misaddressed withdrawal, late copy as a new revision, unknown or missing field, question outside the lock. `verify_integ.py` is a recount by the same author, not a second verification origin.

## Added before the freeze (29 Dec)
- A late copy of a withdrawn event under a new lineage and a new root is accepted by both Scale stores: a store cannot know that a relabelled copy is a copy. Only this lane's check flags it. On the main run no such copy is planted.
- Feasibility: `feasibility.json`, six opened development blocks, dev-1 and dev-2 from `out-corrected`. Its label binds: MECHANICS, one block, any count may be 0 and is then reported as 0. No block, episode or story is replaced after the freeze.
- Tests: 92 of 92 (`tests.json`), after 88 of 89 (`logs/tests-88-of-89.json`, CORRECTIONS 10 and 11).
