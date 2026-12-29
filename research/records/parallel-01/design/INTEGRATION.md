# Integration and return: design

Run ID `integ-01`. Folder `P01/integ`. Read `OVERVIEW.md` first. Kit source: `KIT/04-INTEGRATION-RETURN.md`. Integration starts when the Seed artifact, the 01.10 gate code and the Collective sites exist; it continues if one of them failed, with that step marked.

## 1. Inputs it needs (ready records in `P01/incoming/integ/`)

| From | Artifact | Used for |
|---|---|---|
| Seed | `seed/artifact/seed-v1/` with manifest; `seed/code` selectors | steps 2 to 4 |
| 01.10 | `v110/code/durable.py`, `channel_v110.py` arms, `tree_b.py` | step 3 |
| Collective | `coll/code/site.py`, `packet.py`, `courier.py` | steps 4, 5 |
| **Scale (other agent)** | (a) the import path and call names of its native store adapter: open(path), apply(event), withdraw(lineage), query(goal), rebuild(events), digest(); (b) the targeted-invalidation implementation C if it exists, as a patch against `src/nx` plus its hash; (c) equivalence receipts (0 differences against replay A) for at least two rungs, 1,000 and 10,000 records; (d) for each rung a store file or a deterministic builder, into which integration can append about 60 events of its own scope; (e) per-event timing fields; (f) confirmation that its heavy rungs used `P01/HEAVY.lock`. If Scale delivers only one rung, step 5 runs at that rung and says KINTYPE; if none, step 5 runs on the plain `src/nx` store and "two Scale rungs" is NOT_TESTED. |

Every consumed artifact: digest verified once, recorded in `integ/consumed.jsonl`; a changed payload or unknown schema is refused.

## 2. Panel and case selection

`make_integ.py`: one block, the first nine-world pair in hash order `p01/alloc/integ/0` (pairs recur across lanes, see OVERVIEW O1), 2 episodes x (24 donors + 24 targets: 18 + 6) = 96 stories, salt `p01/integ`, reader 21101-B. Cases are taken **by position before scoring**: episode 0, and for each chain step the first target in id order that meets a structural, label-free condition (stated per step). If no target of the ordinary stream meets it, the step reports 0 and a separately labelled synthetic mechanics fixture (`fixture_integ.py`, hand-built worlds) shows the mechanics. The fixture is never counted as a result.

## 3. The chain (`drive_integ.py`, one process per step, guarded where stated)

1. **Reading and competing explanations.** Read the 96 stories. For the first donor in order whose forecast has at least two different definite terms across worlds: store the forecast vector, the cheapest-proof slots per world, and per world the proof cost (number of links on the cheapest derivation, from `L.look`). Output: which standard questions of other donors separate the rival worlds (`pair19.probes_for`), with the reason in terms of slots. Reuse: `lib/forecasts.py`, `core17.Lang.look`, `bridge.from_trace`.
2. **Two complementary observations.** `policy.choose(..., "pair", ...)` and `"split"`, plus the static script `"first"`; all candidates with V and split are saved. Stop rule: if every V is 0 the controller asks nothing and the abstention is counted.
3. **Replies at A and B, version set, gate.** Sites A and B (Collective processes) own the two chosen donors, ask the oracle, emit evidence events. The candidate stays on a research fork (one origin). A conflicting third receipt (the evaluator's hash-first false world for one more probe, clearly labelled injected) goes through the 01.10 arms: experimental view may change, protected view must hold, `durable_ok` must be false. No generative agent is anywhere in the loop.
4. **Snapshot and sanitized lesson; second process.** Seed-style export of the candidate snapshot (`seed.sqlite3` format) and the abstract events. A fresh guarded process loads the snapshot without oracle access and answers the episode-1 targets (disjoint families). Separately the courier carries the events to D, which combines locally or declines.
5. **D alone; withdrawal at two rungs; late copies; alternative proof.** Courier and sites A to C are stopped. D answers the first target in id order whose answer under D's view differs from its answer under the empty view (structural condition, no label), and returns its proof (rule ids, events, roots) or its abstention reason. Then: the events of the scope are appended to the Scale store at each delivered rung; the root of the first support is withdrawn; **targeted invalidation** (Scale's C, else the store's own recompute) is compared with a **clean rebuild**: affected goals, answers, digests equal, timings recorded. Late copies of the withdrawn event are delivered: no resurrection. Repeat with a rule that has an alternative proof (third support from a second episode on the same pair): the answer must survive the first withdrawal and fall after the second.
6. **Application risk.** For every target whose answer changed between the empty view and the candidate view: prior proof against candidate proof, the rule slots actually used, the lowest-margin read link on the proof (`safety19.Doubt`), all minimum alternatives (`L.look` candidates, kept as a set). Three views are scored after the fact: candidate served; protected answer kept and changed decisions held for new evidence; every change refused. Held or abstained answers are counted as silence, never as correctness.

First-milestone statement, filled with yes / no / not tested per item: changed and correct unseen answer after cold restart without teacher; correct trace through a different installation (single-host: "different process and store"); correct response to withdrawal; real against simulated independence (simulated).

## 4. Tests
Planted wrong answer in the scored file; stale withdrawal; sign flip; missing row; merged lineage; a snapshot whose manifest hash is off by one byte is refused by `load_seed.py`; step 5 with the Scale store replaced by an empty one must fail loudly, not pass.

## 5. Return package (`build_return.py`, in `P01/return/`)

`NovoXpertAGI-Parallel-01-Return-<run>.zip`, `MESSAGE-FOR-CHATGPT.md` (also inside), clock receipt with zip sha256 and size outside the zip. Nothing is uploaded.
```
STATUS.json                 per lane: execution, signal, safety, provenance, permission; measured / simulated / untested / missing; one action; strongest failure; next resource need
REPORT.md                   short executive report
freeze/<lane>/              PLAN.md, FROZEN.json, plan.json, seeds, allocation, feasibility output, environment, patch against PUB (reviewed separately)
rows/<lane>/                aliased per-episode forecasts, choices, alternatives, receipts, candidates, paired target rows, transitions, denominators, opportunity counts, slot counts, calls per condition
telemetry/                  USAGE.jsonl per lane, wall span, overlapping commands, CPU seconds, memory samples, disk peak, bytes exchanged, GPU "none", teacher calls, retries, failed starts, pauses
replay/                     replay.py (standard library, mini solver as in 01.9), one command, its full output from a fresh extract, scorer2 output, negative tests, CORRECTIONS per lane
design/                     these five files
MANIFEST.json               sha256 and size of every payload
```
Stays on the host: items, sealed files, word maps, names, the 80 + controls and everything under `seed/intake`, weights, private paths, the Lead journal. Export uses the aliasing and the label-field scan of the 01.9 export; a scan for any vocabulary word, any person name of the name list, and any `<local>` path must return 0 before the zip is closed.
Replay rules (the 01.9 corrections): the replay regenerates intermediate files and compares integers exactly, rationals exactly, floats at 1e-9; sign counts are recomputed from integers; it is run from a newly extracted copy with 4 and with 5 parts; eight planted changes must all be noticed. Table replay is labelled apart from model inference (the replay does not read stories).

## 6. Cost
96 stories (about 1 min reading), store steps and site processes about 15 min, Scale rungs as measured by that lane, packaging and two replays about 30 min. Disk about 0.3 GB plus the zip (expected under 150 MB; shard by lane if larger).

## 7. How it can fail
No target changes its answer in the one integration block (then the ordinary-stream count is 0 and only the fixture shows mechanics: reported exactly KINTYPE); the candidate changes an answer to a wrong one (reported as the application risk it is); Scale's adapter has another event shape than the lanes' (an adapter function `to_scale(event)` is written in `integ/code` and its mapping is listed; if a field cannot be mapped the step is BLOCKED with the field name); alternative proof needs two episodes on one pair to admit the same slot, which may not happen (then fixture only).
