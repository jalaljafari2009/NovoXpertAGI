# Claude companion for skill transfer and evaluation

**Research plan of 21 December 2026 · Updated for the orchestration prototype on 22 December 2026**

**Place in design 3.0.** [Design 3.0](DESIGN_3.md) is the design and the [roadmap](../ROADMAP.md#the-active-sequence-proposed) holds the only active calendar. This page is the detailed guide to evaluation steps 1 to 9, which test how a node decides when to reuse a shared skill. They keep their numbers, issues and frozen results. The donor and recipient question has its own [transfer study](../research/benchmarks/v3-transfer-v1/protocol.md). Neither study may borrow the other's cases or thresholds.

Start with the [orchestration implementation plan](ORCHESTRATION_PLAN.md). It controls engineering order, file placement and release gates. This companion retains the original study design, issue references and nine research steps. The day ranges in section 3 are the original grouping of that study and are no longer a schedule. Use the [migration crosswalk](MIGRATION.md) to avoid parallel implementations. Check the current implementation before scheduling a step.

[Repository rules](../CLAUDE.md) · [Source and license review](INTEGRATION_REVIEW.md) · [Evidence and strategy](STRATEGY.md) · [Architecture](architecture/README.md) · [Worktrees](worktrees.md) · [Milestones](../ROADMAP.md)

**Research question.** Can a personal node use a previous counterexample to avoid a harmful shared skill on a new task, without spending more search work or surrendering control of its data? The smallest useful result is a replayable decision that changes after evidence arrives. The critical comparison is with a flat library that has the same information.

Each person owns the decision to learn, share or disconnect. A useful shared graph can emerge from exchanging small, consented claims and objections. A local planner uses the world model to predict effects, matches missing conditions to the available capabilities and proposes a temporary plan. The dispatcher assigns one permitted step. A separate check determines what changed. Only the owner can grant the authority it requires.

## 1. Open the checkout and establish the baseline

Run these commands from the project root in a reviewed checkout. Use Python 3.10+ and Git. The standard offline path needs no model, vendor package, token or account.

```sh
git status --short --branch
git log -1 --oneline
git worktree list
python -B scripts/orchestration_demo.py --check
python -B core/world-model/trial.py
python -B research/experiments/skill-transfer/lab/strategy_replay.py --check
python -B research/experiments/skill-transfer/skill-effect-audit/skill_effect_audit.py --check
python -B scripts/check.py
```

The [catalogue demonstration](../core/orchestration/README.md) exercises a small decision loop with invented data. Compare the next choice for an identifier with the choice for a quantity. A planner can predict success while a checker still rejects the draft. Keep those events separate in the trace. The optional goapauto comparison has separate dependencies. The fixed and native paths must run offline without them.

The retry trial should retain failures for reused and unstable keys. The [paired audit](../research/experiments/skill-transfer/skill-effect-audit/README.md) must match 860 reference outcomes and work counts, 5,160 pairs and three frozen files. At 1,500 operations on the wrapped set, the example macro in the [review](INTEGRATION_REVIEW.md) enabled 11 passes and displaced 17. Treat this as a reason to test conditional selection. It supplies no held-out evidence that an adaptive selector works.

Record the base SHA, interpreter version, commands, skipped checks and discrepancies. Preserve unrelated edits and existing worktrees. Verify the selected branch contains the reviewed baseline before starting. If an older worktree diverges, use a fresh topic branch based on the reviewed integration commit. Never reset a contributor's branch to make it match.

**Before a new held-out evaluation** — [mixed workloads #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2), [graph comparison #3](https://github.com/jalaljafari2009/NovoXpertAGI/issues/3) and [fresh families #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9). Write the protocol and manifest checks in step 1 below. Commit them before running a policy on new cases. If independent families are still missing, record the missing evaluation and continue with record-format tests on invented fixtures. Never relabel a locally generated test as independent.

## 2. How a skill enters the system

The [source map](architecture/SOURCE_MAP.md) covers the planners, agent runtimes and research systems. The following decisions cover optional skill interchange and reference policies. No third-party runtime is bundled. Source links and the exact SDK integrity string are in the [pinned review](INTEGRATION_REVIEW.md). Each adapter consumes local data and returns a candidate plus provenance. It cannot write directly to the graph, launch an agent or assign a trust level.

| Project and pinned input | Reuse at the boundary | Write here | Exclude |
|---|---|---|---|
| [SkillClaw 0.4.0](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/skillclaw/skill_bundle.py) · MIT | Start with a single owner-selected UTF-8 `SKILL.md`. For multi-file compatibility, consult `normalize_bundle_rel_path`, `bundle_file_records`, `bundle_tree_sha256` and `bundle_entrypoint_text` on bounded in-memory files. | `adapters/skillclaw/import_bundle.py` should return an inert candidate, a private source digest and a fresh projection ID. Novo owns validation, scope, release and ranking. | Recursive project reads, proxy, session upload, cloud mirror, deletion, automatic installation and trusting `safe_to_publish`. |
| [EvoMap GEP SDK](https://github.com/EvoMap/gep-sdk-js/tree/dc16d000426088f473770f78db181c02c5a74f19) · `@evomap/gep-sdk@1.15.0` | Pin the published artifact and integrity in an adapter-only lockfile. Consult its Draft 7 schemas, `verifyAssetId` and `classifyCapsuleEvidence`. | `adapters/gep/import.mjs` should parse selected local input and emit restricted JSON. Validate it again against Novo's own record contract. Maintain a private external-to-local ID map. | Both Evolver engines, Hub jobs, remote validation commands, automatic publication, vendor ranking, SDK imports from `core/` and following an unpinned default branch. |
| [XferAgent v1](https://arxiv.org/abs/2610.19581v1) · paper only | Use the research ideas of private detail, transient joint retrieval, personal preference and task-linked updates to construct a comparator. | `research/benchmarks/xfer_reference.py`. Implement a bounded personalized PageRank baseline independently, with original fixtures. Document differences from the paper. | No verified software license was located. Do not copy implementation, prompts, tables or datasets. No claim of reproducing the authors' system. |

### Adapter acceptance tests

- **SkillClaw** — reject traversal, symlinks, normalized name collisions, invalid UTF-8, oversized inputs and unsupported attachments. A name is a display label. Identical entry text with a different attachment must yield a different bundle digest. Projecting only the approved file creates a derivative with its own identity. Importing a file containing instructions must have zero execution effects.
- **GEP** — constrain size, depth and supported formats before parsing. Validate a Gene, Capsule or EvolutionEvent against its own schema and verify its asset ID. Only Capsules use the evidence classifier. An incomplete legacy Capsule may pass the ID and classifier checks. Reject it on schema failure. Store a valid reference-only Capsule as a report even if the sender claims success. An EvolutionEvent is a lineage claim. A Gene's validation command is inert.
- **GEP Recipe** — route explicitly to the create-payload schema. It requires `title` and `steps` and does not require a top-level `asset_id` or `schema_version`. Resolve each referenced Gene or Capsule locally and check type and ID. Unknown, optional and fallback steps cannot expand authority. Reject unsupported execution features before step one. Keep rights and receipts in Novo's own envelope for every format.
- **XferAgent-inspired comparison** — derive anchors only from permitted visible inputs. Keep near ties separate. Exclude the receiver's own observations from the shared prior and discard the joined view after each trial. Freeze damping, hop/work limits, tie-breaking and convergence criteria on development data. Charge every edge visit. Compare rewarding every retrieved item with the paired marginal evidence rule. Include an unused retrieved skill as a negative control.

Run the [optional probes](../scripts/interop/README.md) on the pinned sources before changing either importer. A format check only establishes a property of the fixture. Test permissions and observable effects separately. Remove all optional adapters from a disposable checkout and repeat the native suites before proposing integration.

### Ownership checklist for a change

1. Implement the decision logic below inside this repository under its [MIT license](../LICENSE). Preserve the [experiment notice](../research/experiments/skill-transfer/LICENSE). Keep external identifiers and formats out of the core API.
2. Record origin, exact revision, file paths, terms, notices, modifications and reviewer for every external component. If substantial SkillClaw material is adapted, retain its full MIT notice. Keep GEP code and schemas under Apache-2.0 with applicable license, NOTICE, attribution and modification notices when distributed. Credit any adapted CC BY 4.0 specification text separately. Avoid copying when referencing an optional package suffices.
3. Check software, skill text, test data and model output permissions separately. Missing reuse rights block redistribution. Paying for tokens does not establish permission to publish. Consent cannot substitute for a license.
4. Independent authorship keeps the implementation replaceable. MIT grants downstream rights. It does not transfer every contributor's copyright to the company. Never claim exclusive title based on a commit, DCO or repository license.

### When to integrate

After step 3, define an adapter result with `source_kind`, `source_revision`, `source_digest`, `projection_digest`, `candidate`, `warnings` and `rights_ref`. Default the receiver to `unverified` and keep raw bytes private. After steps 4 and 8, try the single-file SkillClaw reader first. Add the GEP bridge only when an actual exchange needs it. Test both under `tests/integration/` with synthetic Novo records and keep any external SDK checks in the optional probe directory. After step 6, the XferAgent-inspired comparator can enter an isolated evaluation arm if its resource accounting is registered. None of these imports should block the native experiment.

## 3. Research steps for the native learning loop

Design 3.0 already covers part of steps 3, 4 and 8 on invented data: a [world journal](../core/orchestration/world.py), predictions made before one observed action in the [service](../core/orchestration/service.py), and data-only [exchange](../core/orchestration/exchange.py) with approval and withdrawal. Check these before creating a file named below. Extend the [native implementation](../core/orchestration/README.md) when a proposed path below overlaps an existing responsibility. The original study paths describe intended interfaces. Keep the decision policy in the core and the [dispatcher](../agents/orchestrator/dispatch.py) focused on authorized local execution. Use the [12 design blocks](architecture/README.md). Begin with one process, local files and SQLite. Keep experimental policies under `research/` until the comparison supports their use in the core. Directory names with hyphens are filesystem paths. Follow the existing [trial test](../tests/unit/test_trial.py) when loading a stand-alone module.

### Steps 1–3 (originally days 1–30) · Freeze the question and make the graph replayable

**Step 1 · B12 · Benchmark protocol.** Create `research/benchmarks/skill-transfer-v1/protocol.md`, `research/benchmarks/skill-transfer-v1/manifest.json` and `tests/reproducibility/test_manifest.py`. Have another contributor design at least three new task families, including tasks without familiar triples. Keep related variants together in training, development or evaluation. Commit the generator, split assignments, seeds, visible cases, sealed fixture digests, policy versions, caps, accounting rules, primary effect, tolerances and stopping rule. Keep the final answers away from the selector and release them for reproduction only after freezing the policies. A missing task, duplicate key or split overlap must fail the manifest check. **Status: local part done** in the [protocol](../research/benchmarks/skill-transfer-v1/protocol.md), [manifest](../research/benchmarks/skill-transfer-v1/manifest.json) and [tests](../tests/reproducibility/test_manifest.py). The three independent families are still missing, so the evaluation split stays `missing`.

**Step 2 · B12 · Equal-budget baselines.** After the manifest commit, add `lab/mixed_replay.py` beside [strategy_replay.py](../research/experiments/skill-transfer/lab/strategy_replay.py). Use `solve` and the existing scoring semantics. Keep the old fixtures unchanged. For mixes of 0%, 25%, 50%, 75% and 100% related assignments, run `personal`, `shared_6` and `probe` at 600 and 1,500 primitive operations. Hold all task lists and library order constant across arms. Save a per-task CSV, summary and input hashes under a new version. Implement `--check` and test byte-identical replay. Evaluate development cases first. Keep the unseen split sealed for the frozen comparison. **Status: done on development data** in [mixed_replay.py](../research/experiments/skill-transfer/lab/mixed_replay.py), with [results and limits](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md) and [tests](../research/experiments/skill-transfer/lab/test_mixed_replay.py). At 600 operations `personal` wins at 0% and 25% related, `shared_6` from 50% upward, and the fixed probe at no mix. No independent evidence exists yet.

**Step 3 · B01, B10 · Durable records.** In parallel with step 2, define an example record under `protocols/evidence/` and document the record contract under `core/graph-kernel/` and implement `core/orchestration/records.py` over the M1 journal. Start with `append(record)`, `resolve(id)` and `export(ids)`. Use a versioned canonical representation, immutable revisions and directed edges. Keep provenance of a report separate from the identity of its receiving mirror. Include the following minimum data.

| Object | Required information |
|---|---|
| Claim or skill revision | Schema, content ID, kind, parent revision, scope, preconditions, conditions to maintain, exclusions, typed effects, verifier revision and provenance reference |
| Prediction | Claim revision, locally visible state reference, intervention, control, expected effect, falsifier, budget and decision revision |
| Observation or counterexample | Prediction ID, independent run ID, fixture and verifier revisions, actual effects, outcome, costs, evidence source and limitations |
| Edge | Source revision, typed relation and target revision. Preserve `supports`, `contradicts`, `narrows` and `supersedes`. |

Test `tests/unit/test_records.py` with an edge before either endpoint, duplicate delivery through two mirrors, two conflicting observations and an ID/content mismatch. Keep missing endpoints pending. Reject a mismatch. Verify that export and restore preserve direction, revision IDs and both observations. An untested hypothesis is allowed. Repeated copies add no evidential weight.

### Steps 4–6 (originally days 31–60) · Predict, intervene and learn one scoped rule

**Step 4 · B02, B07, B08 · Prediction before execution.** After step 3, implement `core/world-model/transitions.py` with `predict(state, goal, candidate, limits)` and `observe(prediction_id, outcome)`. Persist the prediction before dispatch. Reuse the five cases in [trial.py](../core/world-model/trial.py). Only the evaluator sees `logical_id`. With no reliable stable, unique intent key, ask for the missing guarantee or abstain. Test the trace order and the missing-key case in `tests/unit/test_transitions.py`.

In `core/skill-synthesis/recipes.py` translate an approved successful trace into typed local operations. Use [mine and search](../research/experiments/skill-transfer/lab/skills.py) as fixtures. Validate every step, input/output type, exclusion, cost, effect and local verifier binding in `agents/tools/` before starting. A two-step recipe with an unknown final step must produce zero operations. A failed observation remains evidence against the prediction.

**Step 5 · B05, B10 · Compare alternatives.** After steps 2–4, implement `core/causality/paired_replay.py` with `compare(task, policy, candidate, cap)`. Start both arms from clean copies of the same state. Fix the seed, other skills, order, verifier and budget. Log both work counts, both outcomes and whether the candidate was actually used. A change in availability can displace a solution even if the selected program omits that skill. Check `tests/integration/test_paired_replay.py` against the [frozen task pairs](../research/experiments/skill-transfer/skill-effect-audit/results/paired.csv). Derive gains, losses and abstentions independently. Keep control and intervention records even when both fail.

**Step 6 · B04, B06 · Revise one decision.** After step 5, compare shorter fixed probe allowances of 18, 36 and 72 operations with the existing probe on development cases. In `core/learning/scope.py`, implement `revise(previous, training_pairs)`. Associate evidence with a skill revision, observable precondition, verifier version and cap. Use task families for evaluation only. A proposed first rule demotes a matching candidate when training losses exceed gains in that scope. Preserve the original claim and link the narrower revision to the counterexample. Freeze the rule and support threshold on development data. Compare with updates disabled and with the best fixed allowance. In `tests/integration/test_scope_update.py` demonstrate a changed future decision for a matching case and an unchanged decision outside its scope.

### Steps 7–9 (originally days 61–90) · Test the decision and the exchange between owners

**Step 7 · B06, B08 · Evaluate routing under a shared budget.** After step 6, test the scoped policy through `core/orchestration/` and `agents/orchestrator/dispatch.py`. Record the missing condition, candidate effects, relevant evidence IDs, plan revision, remaining budget and stop condition. A changed verifier or revoked grant can invalidate an outstanding step. A duplicate receipt should never dispatch it twice. Allow personal search, a bounded shared probe, one question or abstention in the offline comparison. A model or external tool is eligible only in a separately authorized trial. The planner owns dependencies. A worker receives one job and cannot enlarge its permissions. Recheck the result independently and cancel dependent actions on failure. Test budget exhaustion, tied candidates, denied actions and a failed verifier in `tests/integration/test_dispatch.py`.

**Step 8 · B03, B09, B11 · Two owners, three offline stores.** After steps 3 and 4, implement `privacy/consent/release.py` and `network/replication/receipts.py`. Write a preview with only an approved projection, public fixture, source attribution and terms. Bind release to exact bytes, purpose, destination and owner approval. Keep permission to read, execute, call a model and publish distinct. Prevent prompts, raw code, keys, paths and hidden labels from crossing the boundary. A changed byte or destination requires fresh approval. In `tests/privacy/test_release.py` seed a private marker and inspect every emitted field, filename and log. Missing consent or unknown rights must produce no packet.

Test `tests/distributed/test_objection_roundtrip.py` with the following sequence.

1. A predicts that one stable key per intent will prevent duplicates. It shares only a reviewed synthetic retry case and scoped recipe after local verification.
2. B imports a reported claim into quarantine. A new fixture reuses the key for two different intents. B observes a lost event, cancels the next action and returns a consented objection. A retains both outcomes and narrows the rule.
3. C reconnects after a partition and delivers an old duplicate. No evidence count changes. With the mirror offline, A and B can still inspect, export and decline the skill. Withdrawal blocks future local use under that approval. Already distributed copies cannot be recalled reliably.
4. On a fresh case with an unknown key guarantee the updated planner defers. With a new verified guarantee it can use the bounded recipe. Record both decisions and replay the same cases with the update disabled.

**Step 9 · B12 · Prepare a reproducible report.** After steps 7 and 8, run the frozen comparison only when the independent families and assessment protocol are ready. Save a report and sanitized per-task output. Provide a local decision view, even if initially text only. Distinguish checks repeated by the author from independent replication. Experimental results are publishable only after their contents and release have been approved.

## 4. Decide whether the graph earns its cost

Register the exact rule in step 1 before using the new cases. The following is a proposed starting design.

- Give **personal**, **flat shared** and **linked shared** the same visible information budget, verifier and assignment order. Flat and linked receive identical skills, examples and training outcomes. Only linked can follow edges from applicable preconditions to contrary evidence. Demote an edge only under the frozen rule. Charge lookups, traversal, ranking, retries and search against the cap. Measure learning cost separately. Never expose task IDs, generators, group labels or final grader outputs to the selector.
- Run the same selector with updates disabled. In a separate comparison, allow every arm to request one distinguishing example from an isolated source with a predeclared cost. Reveal only that answer. Report the contribution of the query separately from scheduling.
- Report assigned, passed, abstained, hidden failures, coverage, failed/returned and failed/assigned, paired gains and losses, work and cost by family and cap. Mark undefined ratios when a denominator is zero. In `lab/cluster_intervals.py` use a fixed seed and resample whole families for paired 95% intervals. Pin at least one interval in a test. Six original wrapped clusters warrant caution.
- Predeclare a primary budget and effect, for example the paired difference in correct solves per assignment at 600 operations. Compare against flat and the strongest fixed schedule selected on development data. Require a positive lower confidence bound on each of the mixed and independently authored suites, within the predeclared error and resource limits, before recommending a more complex default. If a simpler schedule matches or wins, retain it and publish the losses. A wide interval crossing zero is inconclusive. Investigate regressions by family before enabling sharing there. Stop immediately on unauthorized disclosure.

The later [independence pilot](../research/benchmarks/README.md) needs an actual model-assisted baseline. Freeze experiments at 0, 100 and 500 relevant verified experiences. Use `control`, `personal` and `shared` on identical assignments and account for local and remote models, planning, grading, failed attempts, human time, review, transport and amortized learning. Report maximum capability and unassisted correct solves separately. Keep unanswered assignments in the denominator.

At 500 experiences the [proposed pilot criteria](blueprints/shared-skills.md) target at least **10 percentage points more independent solves** and **10 points fewer assignments using a model** versus personal. Limit correctness loss to 2 points and cost per correct solve growth to 10% against both baselines. A second owner must reproduce a benefit on their own cases. The current synthetic audit cannot establish lower inference cost, AGI or superiority over another system.

## 5. Hand work to the next contributor

Use the [worktree guide](worktrees.md) and [volunteer index](https://github.com/jalaljafari2009/NovoXpertAGI/issues/26). These are assignments by responsibility. The local branches may be at different revisions. No parallel service deployment is required.

| Branch and tracking issue | First deliverable | Dependency |
|---|---|---|
| `research/benchmarks` [#23](https://github.com/jalaljafari2009/NovoXpertAGI/issues/23) | Protocol, split checks, frozen baselines and per-family reports | Steps 1–2, then 9 |
| `feat/foundation` [#14](https://github.com/jalaljafari2009/NovoXpertAGI/issues/14) | Canonical record and pending-edge tests | Step 3 |
| `feat/world-model` [#15](https://github.com/jalaljafari2009/NovoXpertAGI/issues/15) | Pre-action prediction and post-action trace | Step 3 → 4 |
| `feat/verification` [#22](https://github.com/jalaljafari2009/NovoXpertAGI/issues/22) | Local verifier binding, unavailable and contradictory evidence | Steps 3–5 |
| `research/causality` [#18](https://github.com/jalaljafari2009/NovoXpertAGI/issues/18) | Matched control and intervention, including harm | Steps 2–4 → 5 |
| `feat/learning` [#16](https://github.com/jalaljafari2009/NovoXpertAGI/issues/16) | Typed recipe, scoped update and frozen alternative | Steps 4–6 |
| `feat/reasoning` [#17](https://github.com/jalaljafari2009/NovoXpertAGI/issues/17) | Costed route and bounded composition | Step 6 → 7 |
| `feat/agents` [#19](https://github.com/jalaljafari2009/NovoXpertAGI/issues/19) | One scoped worker and cancellation test | Steps 4 and 7 |
| `feat/privacy` [#21](https://github.com/jalaljafari2009/NovoXpertAGI/issues/21) | Approval bound to bytes and leak tests | Steps 3–4 → 8 |
| `feat/network` [#20](https://github.com/jalaljafari2009/NovoXpertAGI/issues/20) | Offline file exchange, partition and duplicate receipts | Step 8 after release checks |
| `feat/desktop` [#24](https://github.com/jalaljafari2009/NovoXpertAGI/issues/24) | Inspect a prediction and decline a release offline | Steps 7–8 |
| `docs/research-papers` [#25](https://github.com/jalaljafari2009/NovoXpertAGI/issues/25) | Exact reproduction notes, limitations and negative outcomes | Step 9 |

For each handoff, name the issue, base commit, changed paths, external material and rights, tests run, failure cases, observed decision and remaining dependency. Run `python -B scripts/check.py` and `git diff --check`. Keep live publishing, provider calls and network experiments separate from the default test path. A planner comparison can run locally on invented inputs. Activate exchange adapters only after the native record, trust and release checks pass. Removing an adapter should preserve every native decision on the same local records.
