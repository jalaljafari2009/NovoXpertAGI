# Seed Brain 01 r2: design

Run ID `seed-brain-01-r2`. Folder `P01/seed`. Read `OVERVIEW.md` first (abbreviations, lib, namespaces, lock). Kit source: `KIT/plans/SEED-BRAIN-01.md`. Three parts: A (does the graph's joint choice of two examples beat the split choice), B (assemble a persistent seed), C (real teacher data: audit and blocker report).

## Part A. Pair against split

### A1. Question and arms
Per episode the learner sees 24 unread-quality-blind donor stories in draw order, a partial rule table without two slots, and nine worlds (3 x 3 values). Pool 1 = positions 0, 2, ..., 22; pool 2 = positions 1, 3, ..., 23. Each active arm fixes one question from each pool before any reply, receives two replies, applies the same two-family gate, and serves 48 unseen targets.

| Arm | First story | Second story | Role |
|---|---|---|---|
| `no_lesson` | none | none | reference |
| `split` | max split(a) | best mate | **primary control** |
| `pair` | max (V(a, mate), split(a)) | best mate | **primary treatment** |
| `first` | position 0 | best mate | secondary (static script) |
| `informative` | first with split > 0 | best mate | secondary |
| `hash_eligible` | smallest hash among split > 0 | best mate | secondary |
| `forecast_only` | pair rule, V computed with every trace set to "all slots" | same | negative control: value of proof traces |
| `trace_shuffled` | pair rule, traces of the 24 donors permuted among donors (seeded, terms kept) | same | negative control |
| `adaptive2` | split's first, second chosen after the first reply by `diagnosis.second` | | diagnostic, two calls |
| `own_choice` | `lock19.own_choice` and the 01.9 second-stage menu | | historical reproduction, reported apart |
| `all24` | every donor asked | | ceiling, 24 calls, never compared at equal cost |
| `exact_cache` | answers a target only if a received reply has the same family and question | | control, expected 0 hits |

`empty graph` of the kit is `no_lesson` (base table only); it is listed under both names in the output. All selection arms use `KIT/tools/policy.py:choose` unchanged, with salt `"p01/seed|" + episode`. The control arms wrap it: they pass modified `Prediction.traces` to `choose` but the gate after the replies always uses the true traces. All arms compute the full 12 x 12 matrix (cost matching); the time of the matrix is measured once per episode and charged to every active arm; `first` is also reported with its natural cost (12 values).

### A2. Files to write (`P01/seed/code`)
| File | Does | Reuses |
|---|---|---|
| `make_seed.py FOLDER SEALED SPLIT` | panel for SPLIT in dev, main, oom, build, valid | `lib/gen.py:stream_panel` (below) |
| `lock_seed.py part/join FOLDER ROUTE K N` | forecasts of the 24 donors, all arms' choices, digest. Opens no sealed file. | `lib/forecasts.py:desk`, `policy.choose`, `lock19.own_choice`, `diagnosis.second` |
| `recheck_seed.py FOLDER ROUTE` | second implementation of every selection (dev and main), no import of `policy.py` | `pair19.evidence` for the gate, own code for split, V, mate, tie |
| `reply_seed.py FOLDER SEALED ROUTE` | evaluator: replies for the locked questions only, writes `receipts-ROUTE.jsonl` | `lib/oracle.py:raw_reply` |
| `gate_seed.py FOLDER ROUTE` | `policy.resolve` per arm and episode, checks equality with `core17.gate`, writes `candidates-ROUTE.jsonl` | `policy.resolve`, `core17.gate`, `tree19.donor` |
| `store_seed.py STEP FOLDER` | store jobs (A5) | `lib/storeio.py`, `lib/ask.py` |
| `score_seed.py FOLDER SEALED` | joins sealed answers, all metrics | `lib/exact.py`, `KIT/tools/compare.py` |
| `diagnose_seed.py FOLDER SEALED` | cause of each new wrong and lost right (A7) | `safety19.Doubt`, `proofs19.py` logic |
| `feasible_seed.py DEVFOLDER DEVSEALED` | A4 | `lib/exact.py` |
| `test_seed.py` | A8 | none |

`lib/gen.py:stream_panel(folder, sealed, pairs, seed, others, donors=24, siblings=48, out_of_menu=False)`: as the stream part of `make19.main`: `draw(R("stream donors"), 24 * episodes, SHORT, traced=True)` in consecutive blocks of 24, nobody looks at slots; siblings from `draw(R("siblings"), 36 * episodes, LENGTHS)` and `draw(..., 12 * episodes, LENGTHS, bare=True)`; `write` for wording with the extended exclusion lists; two episodes per slot pair (`twin` = block id). Domains from `make19.domain(slot, shapes, seed)` with a fresh "domain statistics" draw of 700. With `out_of_menu=True` the domain of each slot is the three best decoys (true value removed; same `known` ranking), KINTYPE every world is false.

Schemas (JSON, same as 01.9 unless noted):
- `items.json`: `[{id, text, people, genders, question}]`, sorted by id. Never exported.
- `episodes.json`: `[{panel:"stream", episode:"s00", twin:"S00", pair:[a,b], domains:[[..3],[..3]], order:[24 ids]}]`.
- `siblings.json`: `[{id, episode}]`; `registry.json`: `{id: family}`.
- `sealed/answers.json`: `{donor id: {"i,j": {composition, tree, in_tree, text}}}`; `sealed/gold.json`: `{stories:{id:{episode, role, k, answer, edges, chain}}, truth:{episode:[v1,v2]}}`; `sealed/search.json`.
- `panel-<reader>.jsonl`: as `read19.py`.
- `locked-<route>.json`: `{episodes:{name:{worlds, standard:{uid:[uid, root, terms, traces]}, order, plans:{arm:{a, b, value:[num, den], split_a, matrix_digest}}, own:{...}}}, digest, route}`.
- `receipts-<route>.jsonl`: `{episode, arm, uid, reply|null}`; a reply is given only for a question present in the lock.
- `candidates-<route>.jsonl`: `{episode, arm, alive, candidate:{slot: value}, positive_roots, key}` with `key` = `core17.key(candidate)`.
- `tables-<reader>.K.jsonl`: `{episode, case, rules, by:{readout: answer}}`.
- `paired-<route>-<contrast>.jsonl` for `compare.py`: `{block, case, gold, control, candidate}`.

### A3. Order of steps (each line is one process; all inside `heavy.slot`)
1. `make_seed.py dev`, then `reader.read` for 21101 and 22307, then lock, recheck, reply, gate, tables, score on dev. Dev may be scored and looked at freely.
2. `feasible_seed.py`. Write `PLAN.md`, run `freeze.py seed`.
3. `make_seed.py main` and `oom` (the generator runs only after the freeze file exists and checks it).
4. Read main and oom with 21101, then 22307 (shards of 512, resumable).
5. `lock_seed.py` for `21101-B`, then `22307-B`; join; `recheck_seed.py` must show 0 differences. Only now may `reply_seed.py` run (it refuses if the lock digest is missing).
6. `gate_seed.py`, `tables` (4 parts), `store_seed.py` steps, `score_seed.py`, `diagnose_seed.py`, `scorer2.py`.

### A4. Development feasibility and power (before the freeze)
Dev panel: 6 blocks x 2 episodes x (24 + 48) = 864 stories, the 6 dev pairs of `lib/ALLOCATION.json`. Also used as development evidence, already seen: the 24 stream episodes of 01.9 through `KIT/tools/pilot19.py` output.
Compute, on dev, without sealed files:
- `differ_q`: episodes where pair and split lock a different (a, b).
- `differ_state`: episodes where, for at least one of the nine worlds h, `resolve` on the forecast replies of the two locked pairs gives different candidate sets. A block is **structurally informative** if either episode has `differ_state`.
With sealed dev files: block differences d_b (integers out of 96), their variance, share of zero blocks.
Requirements to call the main run confirmatory:
1. Projected informative blocks = 24 x (informative dev blocks + informative 01.9 pairs) / (6 + 12) is 8 or more.
2. Power: centre the 18 development block differences, draw 24 with replacement, add the shift, test "mean - 1.96 SE > 0", 10,000 studies, seed 104729. Power at +.03 must be 0.80 or more. Power at +.018 is reported too (O3).
3. Zero variance or fewer than 3 informative development blocks gives "power unknown".
If 1 or 2 fails: the main run is still executed once, labelled FEASIBILITY_ONLY in `PLAN.md` before generation. No redesign loop beyond one documented change made on development data only.

### A5. Store and guarded serving
For every main episode and the arms `no_lesson`, `split`, `pair` (144 jobs), route 21101-B:
`learn` (two receipts as observations bound to their family roots, schema `novoxpert.brain014-receipt/1`, candidate under origin `candidate-rules`, state `proposed`, one clause of the two roots, quorum 2, as `disputes.gate_pass`); close; fresh guarded `lib/ask.py` process with a unit folder holding only `job.json` (language, pair, partial table, the 48 targets' read links and questions, decoy and probe paths) and the store file; answers written; then on copies of the store file: withdraw root 1 (`World.withdraw` of the receipt lineage), ask; withdraw root 2, ask; `rebuild` from the surviving events in reverse order into an empty store, ask; late copy of a withdrawn receipt under another record name, ask.
Required: store answers equal the table answers for the same rule key in all 144 x 48 cases; after either withdrawal the candidate is gone and answers equal `no_lesson` (two roots are jointly necessary under quorum 2; this is stated, not presented as a discovery); rebuild equals withdrawn state; refused-read counter of every ask process is exactly the number of planted probes; the decoy job and sealed folder are never opened. Unit of failure: one job. The out-of-menu split runs the same 3 arms on its 12 episodes.

### A6. Metrics and decision
Per target: grade in {right, wrong, open, unsupported, quiet} (`exact.grade`, same as `recount19.grade`). Points +1, -1, 0, -1, 0. Block = slot pair (2 episodes, 96 targets), U_b = integer sum / 96.
Primary: `pair` minus `split`, route 21101-B, 24 blocks, `KIT/tools/compare.py --blocks 24 --per-block 96`, plus `lib/exact.py` (slot bootstrap, leave-one-slot-out, leave-best-block-out) and `scorer2.py`. Exact integer counts of positive, negative, zero blocks.
Decision words (registered):
- SIGNAL_FOR_REPLICATION: mean of 0.03 or more, block interval lower bound above 0, leave-best-block-out mean above 0, coverage not lower, feasibility 1 and 2 passed; "fragile" is appended unless slot bootstrap lower bound is above 0 and all nine leave-one-slot-out means are above 0.
- REGRESSION: block interval upper bound below 0.
- INCONCLUSIVE: fewer than 8 blocks with different locked questions.
- NO_GAIN_SHOWN otherwise.
- Safety, separate: any pair-versus-split move right to wrong or open, open to wrong, quiet to unsupported is listed with its trace; one such move keeps deployment blocked whatever the utility says (the pilot had 3).
Secondary, no decision: each arm minus `no_lesson`; `pair` minus `forecast_only` and minus `trace_shuffled`; `split` minus `first`; route 22307-B on the same stories; `all24` ceiling; lesson episodes; distinct global (slot, value) pairs; wrong slot values; replies unknown; cost per verified new value = calls / distinct correct (slot, value); gain per call; chain novelty (targets whose relation-word chain, as a tuple, is in no donor pool of the panel and in no earlier panel; a chain-disjoint slice is reported separately; overlap with the reader's training corpus chains is reported as unknown unless `common.used_wordings` sources can be reduced to chains, which the implementer checks first); exact cache hits; out-of-menu: candidate slots admitted (every one is false confidence), unsupported accepts and wrong answers against `no_lesson`.

### A7. Diagnosis of every lost right and new wrong (pair or split against `no_lesson`, and pair against split)
For each such target write one row: `rule_wrong` (a served slot value differs from truth), `read_broken` (served rules are right, the answer on true links under the same rules is right, the answer on read links is not), `solver_misuse` (rules right, read links equal true links on the cheapest proof, answer still wrong), `scope` (the proof uses a served slot through its mirrored key in a way the gate did not test). Classification uses `Solver` on true edges from `sealed/gold.json`, KINTYPE it is evaluator-only. Counts by class and block.

### A8. Tests with planted faults (`test_seed.py`, all must be noticed)
1. A reply for a question that is not in the lock: `reply_seed.py` refuses.
2. One changed forecast term in a copy of the lock: digest mismatch.
3. Pools swapped (odd positions first): `recheck_seed.py` reports differences.
4. Same family twice in the pools: `choose` raises.
5. A sealed path placed in a unit folder's probe list: refused count rises by one, answers unchanged.
6. One target's answer flipped in a copy of the tables: store-table equality fails; scorer2 and exact agree on the changed count.
7. One paired row removed: `compare.py` raises "incomplete panel".
8. Block sums summed in reverse and shuffled order: identical integers and identical interval.
9. Replay with 4 and with 5 parts from regenerated intermediate files: identical JSON under the frozen comparison (integers exact, floats 1e-9).
10. Receipt copied under a second record name: still one root, no candidate from one family.
11. Withdrawal applied to a stale copy: stale answers are detected (basis digest differs).
12. `tie` under the lane salt differs from the 01.9 salt.

### A9. Freeze list
`code/*`, `lib/*` with `run19/`, `KIT/tools/policy.py`, `compare.py`, `recount19.py`, `src/nx` tree hash, both checkpoints, `ALLOCATION.json`, generator constants (24, 48, 36/12, length laws, 700), arm list, salts, tie rule, reply semantics (`raw`), readouts, gate, store steps, metric code, bootstrap seed and draws, float tolerance 1e-9 (comparison only), decision words, feasibility output, dev logs.

### A10. Cost
Main and oom: 4,320 stories x 2 readers = 42 to 65 min reading; lock about 10 min (12 x 12 x 9 gates per episode is small; forecasts dominate); tables 15 min per reader; store 180 jobs x about 7 processes, about 40 min; scoring 5 min. Memory under 1 GiB. Disk about 1.7 GB.

### A11. How it can fail
Few informative blocks (ties); a positive mean driven by one slot; pair adds wrong answers through correct rules on misread links (seen in the pilot: accurate values did not ensure correct use); the store on `src/nx` behaves differently from the 01.9 store; generator cannot fill 48 episodes with unused wordings (then fewer episodes are recorded, none replaced); reader 22307 disagrees in sign.

## Part B. A persistent seed

### B1. Build
Build panel: 24 episodes on the 24 main pairs of the lane taken in allocation order, one episode each, 24 donors, no targets (576 stories). Arm fixed before the build: `split` (the control of part A; choosing the part A winner would use main outcomes). Batches: episodes 0-7, 8-15, 16-23.
Each episode yields at most two candidate (local slot, value) entries. Mapping to a global rule id: `rid = "rule-" + sha256("p01/rule/1|" + first_type + "|" + second_type)[:16]` from `L.slots[s][0]`; the mirrored key is derived by `L.fill`, never stored separately. Scope string `kinship_text/p01-seed-build`, label semantics version `nt3-types/1` (hash of `K.LEXICON` and `K.INVERSE_TYPE`). Entries merge only on equal `rid`, scope and semantics hash.
Store (`src/nx` World, file `seed.sqlite3`): each receipt is an observation bound to its family root; each episode's candidate is a `lesson`-kind record under origin `candidate-rules`, lineage `rid + "@" + episode`, clause = its two roots, quorum 2, state `proposed`. A rule id is `supported-in-seed` when at least one live episode record names it and all live records agree on the value; `conflict` when live records disagree (held, not served); alternatives across episodes are kept, KINTYPE withdrawing one episode's root leaves the rule alive if another episode supports it.

### B2. Views compared at checkpoints 0, 8, 16, 24 episodes
Validation stream: 144 targets from 144 unseen families (108 with an answer, 36 without, full length law), drawn once under `p01/seed/valid`, never visible to the build. Serving table = the base table with **all slots of the 24 build pairs removed** (all nine three-valued slots) plus the view's rules.
- `empty`: nothing added.
- `exact_cache`: answer only on identical family and question (expected 0).
- `blind`: every value that is fixed in the surviving worlds after the replies, without the two-family positive-proof condition, conflicts resolved by first arrival.
- `admitted`: the store's live, non-conflicting rules.
Snapshots of the four views are hashed at each checkpoint before the validation references are opened; scoring happens once at the end. Report per checkpoint: rules in scope, new rules, reuse (targets whose proof uses a seed rule), conflicts, wrong values, U, coverage, lost rights against the previous checkpoint ("forgotten"), marginal gain per episode and per call.
Cold start and withdrawal: close everything; new guarded process opens `seed.sqlite3` alone and serves the validation set (must equal the `admitted` result). On clones: withdraw the earliest receipt root; withdraw the root of the last independent support of a rule that has two episode supports and then the other; each compared with a rebuild from surviving events (0 differences) and with the expected set of live rules.

### B3. Artifact (`P01/seed/artifact/seed-v1/`)
`seed.sqlite3`; `MANIFEST.json` (sha256 and sizes); `schema.json`; `reader.json` (checkpoint hashes and paths as references, no weights); `rules.jsonl` (`rid`, value alias, state supported / candidate / held, episode supports, roots, uncertainty = number of live supports and conflicts); `events.jsonl` (typed observations with source revision); `load_seed.py` (standard library + `src/nx`, verifies the manifest, opens read-only copy); `EXPORT-DENY.txt` (items, sealed, full table, donor replies as a lookup, weights); `OFFLINE-EXAMPLE.md`; `ROLLBACK.md`. The artifact holds no full rule table and no target lookup. It is a learned seed over a synthetic domain from one verification origin: every rule state is at most `candidate`; the word "supported" is used only in the local sense above. Ready record to `P01/incoming/integ/` with classification `synthetic-quarantine`, `eligible_for_durable_writes: false`.
Cost: 720 stories (4 to 6 min reading), 24 store jobs, under 40 min in all.
Failure modes: build pairs cover a slot only with conflicting values; with all nine slots removed most validation targets stay open at every checkpoint (then the curve is flat and that is the finding); `blind` beats `admitted` on U because the gate is conservative (reported as such).

## Part C. Real teacher data: audit only

Facts found locally: source `nvidia/OpenCodeInstruct` at revision 8f3ba5ba, one shard at `<local>`; licence CC BY 4.0 on the card; recorded permissions: static analysis and frozen inference yes, training no, executing dataset code no, redistribution not reviewed. 80 reserved rows in `<local>`; 20 control slots are placeholders. Pool: `<local>` (11,375 rows), groups for one category in `<local>` (1,791 rows, 1,421 groups). Frozen code reader: `<local>` with `heads/joint-22201.npz`, one profile only.

Steps (`P01/seed/code/intake.py`, reads ids, hashes and group keys; never prints row content):
1. Build `seed_audit.Item` rows: protected = the 80 by `local_id`, `source_row`, `code_sha256`; blocked = the 12 exposed rows of Seed Brain 01 and the 17 calibration groups of Seed Brain 03; pool = rows of `groups.json`. Group keys: `exact:<code_sha256>`, `group:<group id>`, and the keys recomputed by `<local>` (imported read-only). `seed_audit.plan(items, limit=12)`; counts go to `intake-plan.json`, selected ids stay local.
2. Frozen inference on the 12 with the frozen code reader through the Seed Brain 01 inference script (`<local>`, imported, output to `P01/seed/intake/`). Record per row: unsupported profile, no event, parse failure, unverified, conflict, independently checked (only by `keyed_filter.py:syntax_checker`, which is a parser-level check and is labelled KINTYPE; it does not count as a reader or as an independent origin).
3. Thresholds of the kit (8 of 12 usable traces and 6 independently checked) are evaluated and reported. Expected: not met; the first missing typed transition is the one in `<local>`. No expansion to 64.
4. Training: not run. Write `training-manifest.json` (64 / 16 / 32 family counts that would be needed, counts available after grouping, the missing count, seeds, 128 updates, checkpoints 32/64/128) and the command line. Exact blockers: recorded exclusion of training on this corpus; no approved label schema; no reviewed labels; no human controls; no approved harness that may execute corpus code. Real-data numerator stays 0.
Cost: minutes, no heavy slot except the 12-row inference.
