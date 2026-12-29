# NovoXpertAGI-Parallel-01: report

## In three sentences
A lesson from two checked questions raised the points per target on simulated replies (split minus no lesson +0.1280, FEASIBILITY_ONLY), but a gain from choosing the two questions as a pair was not shown over the one-by-one choice, and the pair choice made harmful moves.
Two checkers and four sites worked as designed only inside a simulation: Brain 01.10 mostly shows its own channel model, the shared graph was neither shown equivalent to local learning nor shown better (mean +0.0004, interval wider than the margin .03), and in that graph (not in the taught rules of Scale 01) withdrawal removed every answer that had lost its support.
No origin was real, nobody else has reproduced any run, two product defects of the evidence store are open, and deployment stays blocked in every lane.

## Seed Brain 01 (FEASIBILITY_ONLY)
Question: does choosing two questions as a pair beat choosing the first by itself?
Primary contrast pair minus split, reader 21101, main panel (FEASIBILITY_ONLY): mean +0.0321, block interval +0.0135 to +0.0534, slot interval -0.0010 to +0.0759, net +74, harmful moves 10. Decision NO_GAIN_SHOWN; safety blocked. The pair choice equals the forecast-only choice: net 0.
Learning at all, split minus no lesson (FEASIBILITY_ONLY): mean +0.1280, block interval +0.0924 to +0.1658, slot interval +0.0618 to +0.1899, net +295, harmful moves 2.
Second reader 22307, pair minus split (FEASIBILITY_ONLY): mean +0.0247, block interval +0.0095 to +0.0421, slot interval +0.0000 to +0.0579, net +57, harmful moves 1. Decision INCONCLUSIVE.
Out-of-menu panel (FEASIBILITY_ONLY): pair minus split net 0, split minus no lesson net 0.
Persistent seed after 24 episodes and 48 calls, 144 validation targets (FEASIBILITY_ONLY): 7 admitted rules, 0 wrong; 99 right, 2 wrong, 7 open; without the seed 7 right. Taking every rule without the gate gave 105 right and 2 wrong here.
Registered cold start of the persistent seed: 4 of 144 answers differ from the solver, a failed check. The frozen program adds the mirrored key of a rule that has one key in the table. A corrected copy, run POST HOC: 0 of 144.
Intake of private feedback traces: 12 selected, 3 usable, 0 independently checked, 0 admitted. The training step is prepared and was not run.

## Brain 01.10 (FEASIBILITY_ONLY)
Checker B equals the relation by construction, and the dependence between checkers is simulated; both hold for every number here.
Harm avoided by two independent checkers against one shared source, p = 0.20 (FEASIBILITY_ONLY, B by construction): D mean +0.0551, block interval +0.0324 to +0.0751, slot interval +0.0000 to +0.1016; blocks above, below and at 0: 7, 0, 2; 93% of the largest value that the model allows. Decision FEASIBILITY_ONLY.
p = 0.05 (FEASIBILITY_ONLY, B by construction): D mean +0.0149, block interval +0.0087 to +0.0202, slot interval +0.0000 to +0.0271; blocks above, below and at 0: 7, 0, 2; 98% of the largest value that the model allows. Decision FEASIBILITY_ONLY.
The replies come from a channel model, so D mostly shows the assumption. The slot interval touches 0: fragile. Gate for real origins: NOT_TESTED. Deployment and durable writes: blocked.
Observed error overlap on the unfiltered stream (B by construction): checker A wrong 14 of 122 times, B 0. B cannot err here, so this shows no independence.
Unselected stream (B by construction): 12 episodes, 10 with a lesson, 7 checked with two probes, 0 contradicted. Twelve episodes describe; they do not estimate a rate.
Failure on the way: the first development design filled 1 of its 6 blocks. It was closed unread and replaced before the freeze.

## Collective 01 (single-host simulation, one reply origin)
Shared graph against local learning: mean +0.0004, block interval -0.0373 to +0.0369, slot interval -0.0630 to +0.0652, blocks above, below and at 0: 9, 8, 7. Registered reading (equivalence test, margin .03): EQUIVALENCE NOT SHOWN, and "not worse" NOT SHOWN either; the same by slots. Net +1 point of 2,304. Grades, `D_graph`: 1244 right, 42 wrong, 442 open; `shared_graph`: 1242 right, 39 wrong, 447 open, in 2304 targets. Moves: 136 open -> right, 139 right -> open, 2 wrong -> open, 1 wrong -> right.
Schedule, `shared_graph` against `shared_static` (FEASIBILITY_ONLY, fixed before the freeze): mean +0.1024, block interval +0.0712 to +0.1337, slot interval +0.0461 to +0.1583, blocks above, below and at 0: 17, 0, 7, net +236. No signal word may be used for it.
Complementary stratum (FEASIBILITY_ONLY, engineered on true links, never pooled, no interval claim): 576 targets, `D_graph` 290 right, 7 wrong, 135 open, `shared_graph` 327 right, 7 wrong, 98 open, net +37 of 576. One block of 6 carries 31 of the 37 points. Schedule there: net +59.
Against no lesson: shared graph net +331, D alone net +330. Sharing moves the calls from D to its peers and does not lower their total: 96 calls in both arms, 96 by D against 0 by D.
All registered identity checks are 0 in main and in the complementary stratum: shared, central and local copies of the same records give the same questions, rules and answers, also after a cold restart and a rebuild. Apart from these, 11 arm episodes of main lost the true values from their surviving worlds (0 in the complementary stratum). The cause is 5 probe stories whose links the reader misread; no reply was wrong and no rule was served in them, so the cost is lost lessons. The frozen scorer counts them among the identity checks, a labelling error, because it is not one of the registered checks; so its field `all_identity_checks_zero` reads false for main; its output stays as it is.
Safety: deployment blocked, 139 right answers became open. All harmful moves by contrast: {"lesson_shared": {"open -> wrong": 4, "quiet -> unsupported": 1, "right -> wrong": 1}, "primary": {"right -> open": 139}}.
The four sites are four processes on one host, not four users; one generator and one rule table stand behind every reply, so nothing here is corroborated.
Mechanics, 17 failure types on 6 base cases with 100 runs each: 102 of 102 cells correct, 10,200 runs, 0 failed. Every cell has 100 runs with at least 89 different delivery schedules. 96 cells end in one final state; the 6 cells of "authorized return" end in two, by design. Failures are counted per cell; schedules are not independent trials.
Answers that outlive their support: after the late withdrawal the flat store still served 342 answers that had lost their support (111 in the complementary stratum); the graph served 0 (0).

## Scale 01
Updates, lookups and memory at 1,000, 10,000 and 100,000 records: ordinary changes and questions meet all five frozen targets at 100,000 records with the scoped index. A change to a source that most rules rest on does not: it takes seconds and holds the write lock. The numbers are in `freeze/scale/REPORT.md`.
Reader runs: both stores gave equal answers in every item. SUPPLEMENTARY step 1b: 16 of 24 items answered at each rung. Product defect: after the check behind a rule was withdrawn, 3 answers per rung stayed, because `teach` stores no evidence root.
Deferred hub changes: EXPLORATORY, POST HOC; the numbers are in `freeze/scale/REPORT.md`.

## Integration (case study, simulated origins)
48 targets. Before: 19 right, 0 wrong, 17 open, 12 rightly silent. With the lesson from two questions: 28 right, 1 wrong, 7 open, 12 rightly silent. Moves: 9 open to right, 1 open to wrong.
This is a case study of one block and one slot pair, without an interval. `split` chose the same two questions as `pair`, so the run is no evidence for `pair`. One change is harmful, so deployment is blocked. The injected conflict did not run on this panel (no unspent story can contradict the lesson). The origins are simulated, and nobody else has reproduced the run. The store accepts a late copy under a new origin; only the check of this lane flags it.

Milestone, item by item:
- alternative proof survives the first withdrawal and falls after the second: yes
- changed and correct unseen answer after a cold restart without a teacher: yes
- correct response to withdrawal: yes
- correct trace through a different installation: yes
- independence of the origins: simulated
- independently reproduced by another party: not tested

Failures on the way: in the first development run of block dev-2 the second process answered 1 of 48 targets that the solver leaves open (same cause as the cold start of the seed). It stays in the package as a known failure, beside the corrected rerun. The first run of the lane's tests passed 88 of 89: the expectation of one test was wrong, and it was changed only after a decision (`freeze/integ/CORRECTIONS.md`, items 10 and 11). Both test records are here.

## What was not done
- No real checker, no real user feedback and no second origin was used: every reply is simulated by one generator and one rule table.
- The seed training step was prepared and not run: 0 private traces were admitted.
- Scale stopped at 100,000 records; 1,000,000 was not run.
- The injected conflict of the integration did not run on its main panel, and `split` and `pair` chose the same questions there.
- No other party has reproduced a run. The four sites of the collective were four processes on one machine.
- The replay does not run the reader model again; it starts from the stored reader scores.
- `LEFT-OUT.json` lists what is not in the package, with reasons.

## Replay
Table replay, not model inference. These values come from the check of the draft build of 29 December 2026, made before the final build from the same result files; this text could not hold the check of the zip that contains it. Run the replay on this package: the digest must be the same.
Digest of everything recomputed, with 4 and with 5 parts: `9c30ed134ab74bbf8b1b5a4a4c3a889c341414fd8d5b9f4945faa2b44bd06a06`. 259 checks equal, 194 and 160 seconds. Exit code 3, not a full pass: 5 known failures of the runs are listed as KNOWN FAILURE.
Planted changes: 22, noticed 22. Planted leaks: 15, found 15. Audit: 0 hits in the 906 files of the unpacked folder and 0 hits in the 908 files of the zips (the README and the manifest come in with the split).
