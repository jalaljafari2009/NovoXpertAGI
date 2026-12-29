# Parallel research 01: design overview

Status: design only. Nothing in this folder is a result. Written 28 December 2026 for implementers who have not seen the planning conversation. Lane files: `SEED.md`, `BRAIN-01-10.md`, `COLLECTIVE.md`, `INTEGRATION.md`. Scale 01 is built by another agent in `<local>` and is not designed here.

Abbreviations: PY = `<local>`, always called as `PY -B script.py ARGS </dev/null`. R19 = `<local>`. KIT = `<local>`. PUB = `<local>` (public source, HEAD bd030f5). P01 = `<local>`.

## 1. Facts that shape every lane (measured on this host, 28 Dec)

1. The rule table has 11 slots (alias classes). Slots 8 and 10 have two values, the other nine have three. KINTYPE there are 55 unordered slot pairs, 36 of them with nine worlds. Earlier panels (01.7, 01.8, 01.9 and their rehearsals) used 28 pairs; 27 are unused, 17 of those have nine worlds. Counted from the `episodes.json` files of those runs.
2. The kit asks for 24 held-out blocks plus 6 development blocks in each of three lanes, "a slot pair per block", nine worlds. That is 90 blocks against 36 nine-world pairs. **Blocks cannot be new slot pairs, and they are never 24 independent units: every block is built from 2 of 9 slots.** See objection O1.
3. Host: stagger mode. One heavy job at a time, two torch threads, 4 GiB per job, 10 GB disk kept free (27.6 GB free now). Scale 01 runs in the same window, KINTYPE heavy steps of all lanes share one admission lock (section 4).
4. Reading costs 0.29 to 0.45 s per story with two threads (3,560 stories in 1,030 to 1,600 s). 01.9 needed about 190 KB of disk per story and reader, derived files included.
5. Kit checks pass, `recount19` and `pilot19` reproduce with 0 differences. On the 01.9 stream the post hoc pair-minus-split contrast was nonzero in 6 of 12 slot pairs (21101-B) and 4 of 12 (22307-B), mean +.036 and +.026. Those panels were seen; they are development evidence only.

## 2. Folders, namespaces, seeds

```
P01/lib/            shared code (section 3), frozen once, hashed in lib/FROZEN.json
P01/lib/run19/      verbatim copy of R19/*.py (sha256 must equal the originals)
P01/src/nx/         plain file copy of PUB at bd030f5, no .git, hashed; the only store code the lanes import
P01/seed/           Seed Brain 01 r2        (SEED.md)
P01/v110/           Brain 01.10             (BRAIN-01-10.md)
P01/coll/           Collective 01           (COLLECTIVE.md)
P01/integ/          integrated milestone    (INTEGRATION.md)
P01/incoming/<lane>/  ready records and handed-over artifacts, written by tmp file + rename
P01/HEAVY.lock/     admission token (section 4)
```
Each lane folder has `dev/`, `main/`, `sealed-dev/`, `sealed/` (evaluator only), `tmp/` (its TEMP and TMP), `logs/`, `FROZEN.json`, `PLAN.md`, `CORRECTIONS.md`, `USAGE.jsonl`.

| Lane | Run ID | Hash salt (`core17.SALT`) and seed prefix | Store scope | Family prefix |
|---|---|---|---|---|
| Seed A dev | seed-brain-01-r2 | `p01/seed/dev` | `kinship_text/p01-seed-dev` | `fam-sd-` |
| Seed A main | same | `p01/seed/main` | `kinship_text/p01-seed` | `fam-sm-` |
| Seed A out-of-menu | same | `p01/seed/oom` | `kinship_text/p01-seed-oom` | `fam-so-` |
| Seed B build, validation | same | `p01/seed/build`, `p01/seed/valid` | `kinship_text/p01-seed-build` | `fam-sb-`, `fam-sv-` |
| 01.10 dev, main, prevalence, observed | brain-01-10 | `p01/v110/dev`, `/main`, `/prev`, `/obs` | `kinship_text/p01-v110` | `fam-vd-`, `fam-vm-`, `fam-vp-`, `fam-vo-` |
| Collective dev, main, complementary, mechanics | collective-01 | `p01/coll/dev`, `/main`, `/comp`, `/mech` | `kinship_text/p01-coll-<site>` | `fam-cd-`, `fam-cm-`, `fam-cc-`, `fam-cx-` |
| Integration | integ-01 | `p01/integ` | `kinship_text/p01-integ` | `fam-i-` |

Rules:
- Every random stream is `random.Random(f"{salt}/{what}")` as in `make19.main`. No lane reuses a salt. Bootstrap: `random.Random(104729)` exactly as `KIT/tools/compare.py`.
- Readers: 21101 (primary, readout B) and 22307 (secondary, readout B). Before use, sha256 of each checkpoint must equal the value in `<local>` (`readers`). Reader 23509 is used only where a lane file says KINTYPE. 24733 stays untouched.
- **Slot pairs are allocated once, before any lane generates data**, by `lib/allocate.py` (no data, no reading, seeds only). For each lane L: order the 36 nine-world pairs by `sha256("p01/alloc/" + L + "/0|" + pair)`; main = the first 24 in that order that keep every slot at 6 uses or fewer; dev = the first 6 of the remaining 12. If the greedy pass yields fewer than 24, repeat with suffix `/1`, `/2`, ... The result, `lib/ALLOCATION.json`, is frozen with the lib. Lanes overlap in pairs with each other and with history; this is declared, and lanes are never pooled. The 19 pairs that contain slot 8 or 10 are not used.
- Exclusions for every new panel (extend `make19`): wordings and name sets of all earlier panels listed in `make19.main`, plus `brain019/main/run`, `brain019/dev/run`, `brain019/dev2/run`, plus every panel made earlier in this programme; relation-word chains of 01.7, 01.8, 01.9 (`make19.earlier_chains`) and of every earlier P01 panel. Generation order is fixed: seed dev, v110 dev, coll dev, seed main, seed oom, seed build, seed valid, v110 main, v110 prev, coll main, coll comp, integ. Each generator call receives the earlier P01 folders as `others`.

## 3. Shared code (`P01/lib`), written once and frozen before any lane freezes

| File | Content | Reuses |
|---|---|---|
| `run19/` | copy of R19. Never run a script from it directly except `read19.py` through `reader.py`. | n/a |
| `base.py` | `bind(salt, lane_folder)`: inserts `lib/run19` and the old kit folders in `sys.path` (same list as `common19.py`), imports `common19`, sets `core17.SALT = salt`, `common19.SEED = salt`, redirects the usage log to the lane's `USAGE.jsonl`. Exposes `L`, `RULES`, `K`, `G`, `tie`, `forecast`, `graphs`, `view_of`, `tables_of`, `reciprocal`, `rows`, `write_rows`. | `common19.*`, `core17.tie` |
| `gen.py` | Panel generators (one function per panel type, see lane files). | `make19.draw`, `domain`, `chain_edges`, `earlier_chains`, `write`, `opportunity`, `double_fault` |
| `reader.py` | `read(folder, seed)`: wraps `read19.main`, 2 threads, resumable per line, shard size 512 stories (it stops cleanly at a shard border when `P01/PAUSE` exists), records seconds and peak memory. | `read19.engine`, `read19.main` |
| `forecasts.py` | `desk(ep, stories, registry)` gives `{uid: [uid, root, terms, traces]}` for the listed donors only (no other endpoints unless asked). `to_policy(row)` gives `KIT policy.Prediction`. | `common19.forecast`, `lock19.other_questions`, `core17.endpoints` |
| `tables.py` | every target under every partial rule set of its episode, readouts A, B, S and reciprocal variants. | `score19.tables`, `score19.sets_of`, `readouts.Solver` |
| `oracle.py` | evaluator-only acquisition and checker replies from `sealed/answers.json`. | `score19.raw`, `score19.strict` |
| `exact.py` | `grade`, `points` (integers), block sums as integers, utilities as `fractions.Fraction`, the 104729 bootstrap on integer block sums, slot reweighting, leave-one-slot-out, leave-best-block-out, two-way slot bootstrap (O1). Prints floats only at the end with `repr`. | logic of `KIT/tools/compare.py`, `metrics19.slot_weights`, `metrics19.study` |
| `scorer2.py` | second scorer, written by a different implementer, imports nothing from `exact.py` or `metrics19`. | none |
| `storeio.py` | store steps on `P01/src/nx` (`World`), one process per step. | `disputes.deliver`, `gate_pass`, `served`, `basis`, `observed`; `store19.learn/withdraw/rebuild` as models |
| `ask.py` | guarded answering process, copy of `ask19.py` with the store path changed to `P01/src/nx` and the unit folder as the only data. | `ask19.guard` |
| `heavy.py` | admission lock, pause, memory watcher (section 4). | `common19.usage` |
| `ready.py` | writes and verifies ready records (`KIT/templates/ready.example.json` fields). | none |
| `allocate.py`, `freeze.py` | allocation above; `freeze.py LANE` hashes the lane's code, lib, kit tools, checkpoints, `src/nx`, plan and config into `FROZEN.json`; `freeze.py LANE check` must pass at the start of every later step. | `freeze19.py` as model |

Known traps, all seen in earlier runs:
- `common19.py` registers a usage hook for any script whose name ends in `19.py`, writing next to its own folder. Scripts in `lib/run19` are only imported, and `base.bind` re-points the log, KINTYPE nothing is ever written under `<local>`.
- `core17.tie` reads the module global `SALT` at call time. Set it through `base.bind` before any hash order is computed; a test asserts `tie("x") != ` the value under `"brain-019"`.
- `World(path)` silently creates an empty store for a wrong or relative path. `storeio` asserts `Path(path).is_absolute()` and, for every step except the first, that the file exists.
- `P01/src/nx` (world.py d4447cc) is not the store 01.9 used (`<local>`, b3551ea). `disputes.py` uses no method that was removed, but before any lane freezes, `lib/test_store_equal.py` must replay the 52 development jobs of `<local>` on a copy with both stores and show 0 differences in served rules. If it differs, the difference is recorded and lanes use `src/nx` (the current project store) with the difference named.
- Never load two `core` packages, or two experiments' `common`/`policy` modules, in one process.

## 4. Heavy steps: one at a time

`heavy.py` gives `with heavy.slot(name):`. It creates the directory `P01/HEAVY.lock` atomically (`os.mkdir`), writes owner, pid and start time inside, and removes it on exit. If the directory exists and its pid is alive, the caller waits (no time limit). The Scale agent must use the same lock for its 10k and 100k rungs and for any timing that must be uncontended; this is the one request to that lane from scheduling. Before entering, `heavy` requires at least 6 GiB available memory and 12 GB free disk; inside, a watcher thread samples the process tree's private bytes every 5 s, writes the peak to `USAGE.jsonl`, and sets the pause flag when the tree passes 4 GiB or host available memory falls under 4 GiB. Heavy = any reader pass, any generator call, table and forecast steps over more than 12 episodes, store batches over 50 jobs, the Collective permutation batches.

Order (S = Seed, V = 01.10, C = Collective). Light steps of other lanes proceed while one heavy step runs.

| # | Step | Stories read | Estimate |
|---|---|---:|---|
| 0 | lib, allocation, tests, store equality | 0 | 15 min |
| 1 | S dev: generate, read 21101 and 22307, forecasts, feasibility, freeze S | 864 x 2 | 35 min |
| 2 | V dev: generate, read 21101, feasibility, freeze V | 1,044 | 30 min |
| 3 | C dev: generate, read 21101, feasibility, freeze C | 1,152 | 30 min |
| 4 | S main and out-of-menu: generate, read both readers, lock, replies, store, serve, score | (3,456 + 864) x 2 | 2.5 to 3.5 h |
| 5 | S build and validation | 720 | 40 min |
| 6 | V main, prevalence, observed (observed needs no reader) | 4,176 + 288 | 1.5 to 2 h |
| 7 | C mechanics (no reader) | 0 | 20 to 40 min |
| 8 | C main and complementary | 4,608 + 1,152 | 2 to 3 h |
| 9 | Integration and replay from a fresh extract | 96 | 45 min |

Total: about 21,900 story readings, 1.8 to 2.7 h of pure reading, **9 to 13 h of serial heavy time** for these three lanes and integration, Scale not included. Disk: about 4.5 GB (budget 6 GB; stop and report if a lane passes its share: S 2.2, V 1.2, C 1.8, integration 0.3). Memory: reader process peaked at 762 MiB in 01.9; everything else is below 500 MiB.

## 5. What the kit asks that is impossible or already answered here

| Kit request | State | Exact blocker or answer |
|---|---|---|
| A slot pair per block, nine worlds, 24 + 6 blocks in three lanes | impossible as written | 36 nine-world pairs exist; 17 unused. Fix in section 2 and O1. |
| 12 visible CPUs / 8 threads, 40 GiB free disk, 8 GiB job budget | not available | preflight says stagger: 12 GiB free memory, 27.6 GB disk. Fallback mode of `02-INFRASTRUCTURE.md` is used. |
| A second independent verification origin | unavailable | all replies come from one generator and one rule table. 01.10 gets two mechanisms with shared ancestry; real-origin gate stays NOT_TESTED. |
| Real signing and verification of packets | missing capability | PUB `core/orchestration/exchange.py` has digests only; docs mark signatures as proposed. Collective uses a labelled HMAC stub with fixture keys. Blocker for external use. |
| Training arm of Seed C on the real corpus | excluded | `<local>` <finding> and the dataset record: static analysis and frozen inference only, executing dataset code prohibited, redistribution not reviewed. This design's own rules also forbid training. Command and manifest are prepared, not run. |
| The 20 planned controls | do not exist | `<local>` holds 20 placeholders with status missing; the 20 machine-made controls of AI-Review-01 do not count. |
| Expand intake to 64 families if 8 of 12 give traces | expected not to trigger | the frozen code reader covers one profile, found by a parser in 1 of 3,578 rows; Seed Brain 01 had 0 of 12 admitted. First missing typed transition is already named (`<local>`). |
| Verify 01.9 baseline, replay | answered | 0 differences, see `P01/LOG.md`. Not repeated. |
| "Reader 21101-B if the manifest confirms identity" | answered by a hash check at step 0 | `brain019/plan.json` readers. |
| GPU evaluation, four physical sites, one million records | out of scope here | no GPU; one host; Scale lane decides its own rungs. |
| Push, publish, patches to remotes | not authorized | local patch files only. |

## 6. Objections to the kit's design, with fixes (details in the lane files)

- **O1. Blocks are not independent.** Nine slots generate all 24 blocks; each slot enters about 5 blocks. A percentile bootstrap over 24 blocks treats them as independent and is too narrow if effects are driven by slots. Fix, frozen for all lanes: the kit's block bootstrap stays the registered primary interval; in addition a two-way slot bootstrap (resample the 9 slots with replacement, weight a block by the product of its two slots' multiplicities, 10,000 draws, seed 104729) and leave-one-slot-out (9 values). A "signal" additionally needs the slot-bootstrap lower bound above 0 and all 9 leave-one-slot-out means above 0; otherwise the word is "fragile". The effective number of units is reported as 9, not 24.
- **O2. Seed primary can tie by construction.** Pair and split use the same mate rule, KINTYPE they select the same two questions whenever the best-split first story is also the best-pair one. 01.9 pilot: half the slot pairs tied. Fix: count on development how many blocks select different questions and reach different candidate sets in some world, before freezing (the 01.9 lesson).
- **O3. The +.036 pilot effect is a selected, post hoc number.** Expect shrinkage. Power is simulated at +.03 and also at +.018 (half the pilot effect) and both are reported.
- **O4. 01.10 primary threshold is arithmetically out of reach.** Harm under rho = 1 minus harm under rho = 0 is at most p times the mean harm when both checkers sit in the same false world. At p = .05 with the 01.9 value .399 that is about .020, below the required .03. Fix: compute the bound on development; if below .03, declare the p = .05 row FEASIBILITY_ONLY in advance and register p = .20 (bound about .08) as the powered row, with the kit's gate unchanged for both.
- **O5. "Single origin, two calls" equals "dependent, rho = 1"** under the kit's own persistence rule (a checker keeps its world for the lesson). The arm is kept and reported as an identity check, not as a finding.
- **O6. Observed A/B error overlap is unidentified by construction** if panels keep the generator's filter that accepts a story only when table and family tree agree. Fix: the observed stream switches that filter off and uses other endpoints too.
- **O7. Collective primary has expectation zero.** Shared graph and matched local graph get 24 donors each from the same generator, same selector, same calls: exchangeable. The contrast measures transport loss, not gain. Fix: register it as an equivalence test (margin .03) and name where a gain can exist: the complementary stratum, cost at D per correct answer, and exact equality with central replay.
- **O8. Flat table against graph cannot differ in utility** on clean streams, because both serve the same values through the same solver. The difference exists only after withdrawal or conflict. Fix: a scripted withdrawal in every episode, with stale answers counted.
- **O9. Truth leaks through the partial table.** In every episode the learner is handed 9 of 11 slots and a menu of three values. This is bounded menu selection, not rule discovery; every report says KINTYPE, and Seed B measures what a seed holds when only admitted values are kept.
- **O10. Acquisition replies and target references share one generator.** No arm can be called independently verified. Statuses for provenance stay "single origin".

## 7. Rules that hold for all lanes

- Development panels are scored freely; main panels are generated only after `freeze.py` wrote the lane's `FROZEN.json`. No block, episode or story is added, replaced or dropped after that. Absent strata are recorded.
- Selection, forecasts, locks and served answers are written and hashed before `sealed/` is opened by the scorer. Selector, store and asking processes never get `sealed/` (ask guard probes count refused reads; a nonzero-refusal positive control is required).
- Sums: integers per block, `Fraction` for means, sign counts from integers. Floats are produced once, at printing. The replay recomputes from freshly generated intermediate files, not only from shipped ones, and is tested with a different number of parts (4 and 5).
- No story text, name or relation word leaves the lane folders. Rows for return use aliases as in the 01.9 export (`<local>`), with the label-field scan of `CORRECTIONS-19.md` 11:49.
- The 80 reserved examples and the control slots are never read by any step of this programme except by id and hash for the overlap audit in `SEED.md` part C.
- Simulated replies, simulated independence and single-host sites are named as such in every table header.
- Each lane ends with one of: BLOCKED, NOT_TESTED, FEASIBILITY_ONLY, INCONCLUSIVE, NO_GAIN_SHOWN, SIGNAL_FOR_REPLICATION, REGRESSION, separately for execution, signal, safety, provenance, permission. Journal entries in `<local>` are made by the coordinator through its own tools; lanes never write there.
