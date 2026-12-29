# Collective 01: design. Can D learn what its own evidence did not teach it?

Run ID `collective-01`. Folder `P01/coll`. Read `OVERVIEW.md` first. Kit source: `KIT/plans/COLLECTIVE-01.md`. Everything here runs on one host: four processes with four stores. Every table header says **single-host simulation**. No participant, endpoint or upload.

## 1. Topology

```
P01/coll/sites/{A,B,C,D}/   store.sqlite3, inbox/, outbox/, journal.jsonl, register.json, key.stub, tmp/
P01/coll/courier/           courier.py state, delivered.jsonl
P01/coll/evaluator/         sealed files, fault schedules (never readable by sites)
```
- `site.py SITE_FOLDER`: one long-lived process per site, started by `drive_coll.py` with `cwd` = its folder, environment reduced to PATH, SYSTEMROOT, WINDIR, TEMP/TMP = its `tmp`, and an audit hook (model: `ask19.guard`) that allows opening files only under its own folder, the Python library and the code folders, and connecting only to its own `store.sqlite3`. Sockets, subprocesses and other sites' folders are refused and counted. Commands arrive as JSON lines on stdin, results leave on stdout; the driver holds no site state. This is a tripwire, not a sandbox (it does not filter directory listing); the report says KINTYPE.
- `courier.py`: the only code that reads an `outbox` and writes an `inbox` (tmp file + rename). It checks the packet against the allowlist (section 2), counts bytes, and applies the evaluator's delivery schedule (order, duplication, delay, drop). It never opens a store.
- Identities: site ids and HMAC-SHA256 fixture keys (`key.stub`, generated from the lane salt, labelled `UNAUTHENTICATED-STUB` inside the file). D's `register.json` maps publisher to key and to **declared checker ancestry**. The project has no signing interface (`PUB/core/orchestration/exchange.py` takes an already authenticated publisher string): this is the blocker for external use and is reported as such.
- Host count is not verifier count: all four sites get replies from one oracle. Every receipt carries ancestry `gen:nt3-family`, KINTYPE nothing is corroborated.

## 2. Packet (`private/p01-rule-evidence/1`), an adapter in the copy

Why a new schema: the product's `novoxpert.lesson/2` has one fixed target and cannot name a slot coordinate or a version set (Induce 01 already hit this). The adapter lives in `P01/coll/code/packet.py`, validated by a subclass of the `LessonPolicy` idea of `<local>` and delivered through `exchange.prepare` / `exchange.Recipient.receive` of `P01/src/nx`; boundary: it is a research schema, not a product format.

Closed field list (unknown or extra fields are rejected; maximum 4,096 bytes):
`schema, kind ("evidence" | "withdrawal"), publisher, lineage, revision, scope (opaque hash of slot pair + semantics version + reader hash), coordinates:[rid, rid] (global rule ids as in SEED.md B1), worlds_digest, compatible:[world indices still possible after this reply], votes:{rid: bool} (does this observation give a positive-proof vote for the slot in every compatible world), root (family id hash), mechanism, ancestry:[ids], sequence, valid_until (integer step of the logical clock), evidence ("sha256:" + digest of the local receipt), tag (HMAC stub)`.
A withdrawal has only `schema, kind, publisher, lineage, revision, scope, sequence, tag`.
Not in a packet: text, names, questions, forecasts' terms, the reply term itself, paths, code, weights, labels. A packet is an **abstract typed event**: "an observation from family R leaves these worlds possible and votes for these slots". It is a proposal: D recomputes everything.

D's rule (`site.py:combine`): the candidate for slot j is the value shared by all worlds in the intersection of `compatible` over live, valid, non-withdrawn events of that scope, provided at least two distinct roots vote for j; a sender's version set with more than one value for j is never narrowed by D alone ("no strengthening"). This is `policy.resolve` re-expressed on abstract events; `test_coll.py` proves equality with `policy.resolve` on 500 random receipt sets. KINTYPE D forms the rule locally or declines; no sender can hand D a finished rule.
Store mapping at D (`World` of `src/nx`): each event is an observation `Key(owner="site-D", store="peer:" + publisher, schema, record=lineage, revision)` bound with `root=` its family root; the candidate is a record under origin `candidate-rules` with one clause of the voting roots, quorum 2, state `proposed`. Withdrawal = `World.withdraw` on the lineage, which also revokes the root, KINTYPE every dependent candidate and cached answer falls; an event that returns under a new revision must use a new root name (store rule) and is accepted only if the register lists that revision as authorized.

## 3. Experiment 1: mechanics (no reader, no heavy reading)

Base cases (3 fixtures built with `mini_kin`-size synthetic worlds, plus 3 real early cases taken from the Collective dev panel by fixed position): each has a rule with two supports, a rule with an alternative proof (three roots, two clauses), and an unrelated rule.
Failure types (16): clean transfer, unrelated lesson, renamed copy, duplicated origin through two peers, reversed delivery, invalid issuer (bad tag), wrong scope, ambiguous stronger consumer, stale revision, conflicting values, late authenticated withdrawal arriving before the original, relay outage, restart of D between deliveries, replay of an old packet, crash before acknowledgement, return under a newly authorized revision.
For each type and base case: 100 delivery permutations fixed by `random.Random("p01/coll/mech/<type>/<case>")` (the first is always the natural order). Renamed copy uses 100 different record names. 16 x 6 x 100 = 9,600 runs; a run resets the four stores from templates (file copy), delivers, asks D, then (where the type includes it) withdraws and asks again, and rebuilds D from its surviving events in another order.
Checks per run, all exact: expected final state of D from a small independent reference (`reference.py`, sets and dictionaries only, no store); authorized event set equal under every permutation (convergence); no duplicate counted twice; one root = one vote whichever peers relayed it; answers after withdrawal contain no descendant of the revoked root; the alternative proof still answers; rebuild equals incremental; restart equals no restart; nothing in any payload matches a site folder name, a path, or a story id (regex scan); bytes per packet. After `valid_until` an event without refresh is marked stale and D abstains; during a partition D's answer is reported as "not knowable at D", never as an error of D. Failures are counted per base case and type (6 x 16 cells), not as 9,600 independent trials.
Crash tests: kill the D process after the store commit and before the acknowledgement line; the courier redelivers; result must equal single delivery.
Cost: each run about 0.1 to 0.2 s with persistent site processes: 20 to 40 min.

## 4. Experiment 2: learning

Panel (`lib/gen.py:collective_panel`): per episode 48 donors in draw order (positions 0-23 "shared", dealt round-robin to A, B, C: 8 each; positions 24-47 "local", owned by D) and 48 targets (36 + 12) at D. Two episodes per block, 24 main blocks: 4,608 stories; dev 6 blocks: 1,152. Donors are one unscreened draw; nobody looks at slots. Reader 21101-B only.
Complementary stratum (separate panel, 6 pairs from the lane's dev allocation order continued, 12 episodes, 1,152 stories): built on true links KINTYPE that no local donor of D uses slot 1 of the pair on its proof (`x["used"]` from `make19.draw(traced=True)`) and at least two shared donors do. Engineered, labelled, never pooled with the ordinary stream.

Budget in every matched arm: 24 candidate donors, two probes fixed before any reply, one from each parity pool of that arm's 24 in draw order, at most four primitive calls (two are used; the other two are spent only in the arm named below), then no teacher. Selector: `split` (primary), `pair` exploratory, `first` for the static script.

| Arm | Candidates | Who selects and asks | What D holds |
|---|---|---|---|
| `D_cache` | D's 24 | D | reply lookup only |
| `D_graph` (comparator) | D's 24 local | D, `split` | its own two receipts, local gate |
| `shared_flat` | the 24 shared | sites, `split` | a flat `rid -> value` entry, no roots, no validity |
| `shared_graph` (treatment) | the 24 shared | sites, `split` | abstract events, local combine, withdrawals |
| `shared_static` | the 24 shared | sites, `first` | as `shared_graph` |
| `central` | the 24 shared | one process holding the union of the same records | same gate, no transport |
| `exact_local` | the 24 shared, handed to D as local | D, `split` | identity control: must equal `shared_graph` and `central` rule sets in every episode |
| `plus4` (secondary) | shared 24 | sites, each probe checked twice (A and A2 of BRAIN-01-10 section 1) | cost row for the 4-call budget |

Selection in the shared arms without a shared interpreter: each site computes forecasts for its own 8 donors and sends D-independent **selection summaries** to the coordinator role played by site A: `{uid alias, root, terms as aliases, traces}` (this is the `Prediction` content; it stays inside the A/B/C trust group and is not a D packet). A runs `policy.choose`. The owner site of each chosen donor asks the oracle and emits the evidence packet to D. Each arm starts from its own immutable copy of D's initial store (file copy, digest recorded).
After serving the 48 targets: D's process is killed, all other sites and the courier are stopped, a fresh D process opens its store alone and answers again (must be identical); then the scripted **withdrawal** of the root of the first probe is delivered late through the courier, D answers again, and the result is compared with a rebuild from surviving events (O8: `shared_flat` cannot invalidate; its stale answers are counted as harms). Leave-one-donor: remove each of the two supporting events in turn on copies.
Transfer trace per changed answer at D: the proof's rule ids, the live events and roots behind each, proof that removing a root removes the answer (from the withdrawal run), no exact lookup, no oracle call by D (counter is zero).

## 5. Metrics and decisions

Grades, points, blocks as in SEED.md A6 (96 targets per block).
- **Registered primary (kit):** ΔU = `shared_graph` - `D_graph`, ordinary stream, 24 blocks, `compare.py` plus slot analyses. **Declared before the run (O7): the expected value is 0**, because the two arms get exchangeable donor sets, the same selector and the same calls. The result is therefore read as an equivalence test: transport is "not worse" if the block interval's lower bound is above -.03. A positive interval would be a chance finding or a bug (first check `exact_local`), and is reported as INCONCLUSIVE pending replication, never as a discovery. The kit's quality rule (ΔU of .03 or more etc.) is still computed and printed.
- **Identity checks (integers, must be 0 differences):** rule sets of `shared_graph`, `central` and `exact_local` equal in all 48 episodes; cold restart equal; rebuild equal.
- **Graph against flat:** not utility on the clean stream (identical by construction) but stale answers after the scripted withdrawal: count of targets where the arm still serves an answer whose only support was withdrawn, per block; `shared_graph` must have 0.
- **Schedule:** `shared_graph` - `shared_static` (split against first with identical operators and budget), secondary.
- **Complementary stratum:** `shared_graph` - `D_graph`, 6 blocks, descriptive only (6 engineered blocks cannot carry an interval claim); statement required by the kit: "gain only in the deliberately complementary panel" yes or no.
- Costs: calls by D (0 in shared arms) and by all donors; forecasts computed per site; bytes per packet and per net correct target; correct answers per D call (undefined when D calls 0: then report donors' calls per net correct); relay steps; share of blocks whose gain rests on one peer.
Words: equivalence shown / not shown for the primary; SIGNAL_FOR_REPLICATION only for the schedule contrast under the SEED.md A6 rule; FEASIBILITY_ONLY for the complementary stratum; provenance "single origin, single host"; real-origin status unavailable.

## 6. Development feasibility
On the 6 dev blocks: (1) `exact_local` identity holds; (2) variance of block differences `shared_graph` - `D_graph`, from which the half-width of the 24-block interval is projected: the equivalence reading needs a projected half-width of .03 or less (10,000 simulated studies with centred dev differences); if wider, the primary is declared FEASIBILITY_ONLY in advance; (3) blocks where `split` and `first` lock different questions on the shared 24 (needs 8 of 24 projected for the schedule contrast); (4) the complementary construction can be filled for at least 4 of 6 pairs on a dev-seeded trial draw.

## 7. Files (`P01/coll/code`)
`packet.py` (schema, allowlist, HMAC stub, size), `site.py` (commands: init, forecast, select, ask, emit, receive, combine, serve, withdraw, rebuild, digest), `courier.py`, `reference.py`, `drive_mech.py`, `make_coll.py`, `drive_coll.py`, `score_coll.py`, `feasible_coll.py`, `test_coll.py`.
Reuse: `exchange.Policy`, `ScopePolicy`, `prepare`, `Recipient.receive` (`P01/src/nx/core/orchestration/exchange.py`); `World.admit_evidence`, `withdraw`, `project`, `evidence` (`world.py`); `<local>:publish`, `withdraw`, `b.py:on_withdraw`, `after_restart` as models (their `product/` store is older; do not import it); `lib/forecasts.py`, `lib/tables.py`, `lib/oracle.py`, `lib/ask.py` guard, `policy.choose`, `policy.resolve`.
Rows: `mech.jsonl` `{type, case, permutation, delivered, outcome codes, final_digest, expected_digest, equal, bytes}`; `learn.jsonl` `{block, episode, arm, selected:[aliases], calls, packets, bytes, rules key, restart_equal, after_withdrawal key, rebuild_equal}`; `paired-*.jsonl` for `compare.py`; `traces.jsonl`.

## 8. Tests with planted faults
Packet with one extra field; with a path-like string; with a wrong tag; oversize; same event relayed by B and C counted once; a withdrawal that arrives first then the original (original must not become live); a stale revision after a newer one; a sender version set of two values with D asked to serve (must abstain); a site trying to open another site's store (refused counter rises); courier duplicate after crash; a stale answer planted in D's cache after withdrawal (detected by basis digest); one flipped answer in a copy (both scorers agree); `combine` against `policy.resolve` on 500 random sets; permutation count exactly 100 per cell; a mechanics cell with zero executed runs fails the gate.

## 9. Freeze list
All code, lib, packet schema and field list, key stub rule, fault list and permutation seeds, arm table, deal rule (positions and round-robin), selector, withdrawal script, logical clock and `valid_until` rule (10 steps), metrics, the equivalence margin, feasibility output, allocation.

## 10. Cost
Reading 5,760 main stories: 28 to 43 min; dev 6 to 9 min. Forecasts for 48 donors per episode: about 25 min. Tables 20 min. Arms: 8 arms x 60 episodes with persistent processes and file copies, about 40 min. Mechanics 20 to 40 min. Total 2.5 to 3.5 h. Memory: four site processes at about 60 MiB each plus the reader alone in its own step. Disk about 1.8 GB (store copies are deleted after their digest and answers are recorded, except for failing runs).

## 11. How it can fail
`exact_local` differs from `shared_graph` (a transport or mapping bug: stop and fix before main, on dev only); the equivalence interval is too wide; the complementary stratum cannot be built from unscreened draws; root revocation in the store is permanent, KINTYPE "return under a new revision" needs a new root name and the register must carry it (if the register logic is wrong, authorized returns stay dead: counted as a failure of the lane, not hidden); SQLite takes a write lock even for readers, KINTYPE D must be the only opener of its file; the audit hook is bypassable by design and proves no isolation.
