# Engineering plan for a graph that chooses the next step

[Agent entry](../CLAUDE.md) · [Architecture](architecture/README.md) · [Source decisions](architecture/SOURCE_MAP.md) · [Migration](MIGRATION.md) · [Research companion](CLAUDE_ROADMAP.md) · [Workstreams](worktrees.md)

**Design 3.0 (23 December 2026).** The target is now the [full design](DESIGN_3.md), and [V3.md](V3.md) tracks what is built. This page stays valid for its milestones and identifiers. Where the two disagree on direction, follow design 3.0 and the [status page](STATUS.md).

**Implementation order for Claude Code and maintainers.** Start by reproducing M0. M1 to M3 are implemented, so the next milestone is M4. Check the current tree before creating a module. Paths in code font below that have no link are proposed destinations. The research companion governs study design. It does not move optional integrations ahead of local evidence.

## Product outcome and responsible boundary

A person gives a private coding assistant a goal, the conditions for success and a budget. The assistant explains which condition is missing, proposes the least costly permitted route it can find within the search limit, checks one outcome and revises its next choice. A new locally reviewed capability can change the route without editing a central workflow. A user can decline any suggestion, keep contrary evidence, use a different planner and leave with a working local history. No core action requires payment, a hosted account, a network or a model.

The public benefit comes from exchanging small, approved findings across independently run collections. Imagine one programmer paying to discover a regression and another learning when that fix is inappropriate. The second node should be able to test the condition without downloading the first project or adopting its trust policy. Any reduction in repeated work, model calls or hardware dependence must be measured. General intelligence remains a long-term question.

The graph represents options. Algorithms still have to resolve the evidence, select a route and enforce limits. The owner supplies the purpose. Workers cannot create a new purpose or expand a grant. A proposed subgoal is justified by an open condition on a path to the owner's goal. A proposed experiment to distinguish two hypotheses has its own forecast, cost ceiling and stop condition.

## How the milestones fit design 3.0

Design 3.0 adds two stages before this plan's first step. A reader proposes relations from an observation, and a scoped admission decides what may enter the world model. The steps below then plan, check permission and run one action. See the [data flow](architecture/README.md#from-observation-to-one-checked-action).

| Milestone | Part of the design | State under design 3.0 |
|---|---|---|
| M0 | [Section 8](DESIGN_3.md#8-the-graph-directs-the-agents), planner and supervisor | Done. Reused unchanged by the rehearsal. |
| M1, M2 | [Sections 5](DESIGN_3.md#5-how-the-graph-comes-into-existence) and [6](DESIGN_3.md#6-a-correction-must-reach-the-right-decisions), history and working view | Done. A separate [world journal](../core/orchestration/world.py) adds provenance and withdrawal beside them. |
| M3 | [Section 3](DESIGN_3.md#3-the-first-useful-session), one checked local task | Done on invented data. The receipt rehearsal is a second case. |
| M4 | [Sections 9](DESIGN_3.md#9-decide-which-question-is-worth-asking) and [10](DESIGN_3.md#10-the-learning-loop-in-operation), when to reuse, investigate or abstain | Next. The fixed diagnosis order in [learning.py](../core/orchestration/learning.py) is not the learned policy of M4. |
| M5 | [Section 11](DESIGN_3.md#11-a-global-graph-without-a-central-owner), exchange | A local data-only seam exists. The [claim format](specifications/exchange-claim.md) waits for the owner. |
| M6, M7 | [Sections 14](DESIGN_3.md#14-the-decisive-transfer-study) and [15](DESIGN_3.md#15-how-expansion-decisions-are-made), evidence and expansion | Not started. The transfer study is a separate protocol and does not replace M6. |

Inducing rules ([section 7](DESIGN_3.md#7-how-experience-becomes-a-skill)), the reader for code and the seed have no M milestone. They wait for the 100-record audit ([T20](TASKS.md)).

## One decision, end to end

1. Resolve the latest allowed observations for one task revision. Give contested and unknown facts separate states. A prediction or an imported endorsement cannot satisfy a precondition.
2. Subtract accepted facts from the goal. Walk backward from the gaps through locally registered producers. Include requirements and maintained conditions. Retain the reasons for rejected candidates.
3. Compare feasible routes under the remaining budget. The current implementation uses positive effects, integer action units and bounded uniform-cost search. A capped search must not assert impossibility. Check the entire route again, including any external solver proposal.
4. Recheck the live view and the binding, then dispatch only the first authorized step. Stage its output. A separate verifier tests the proposed effect. Charge actual work even when rejected. A late result must never commit to a newer task revision.
5. On confirmation, resolve a new view. On disagreement, keep the prediction, attach the observation and reopen the affected condition. On missing information, name the smallest useful question. Stop for a denied grant, expired budget, cancellation, exhausted search or a verified goal. Do not silently retry a forbidden action through another worker.
6. Keep the trace private. On explicit request derive a small candidate claim with invented evidence. A reviewed export and a receiver's independent check are separate later milestones.

### Contracts to own in Novo

| Record or view | Minimum information | Writer and lifetime |
|---|---|---|
| Goal and policy | owner scope, desired facts, acceptance test, revision, allowed capabilities, work and time ceilings | Local owner. Grants expire locally and never arrive through imports. |
| Observation | event ID, scope, subject, value or private reference, source, check revision, supporting or opposing relation, parent revision | Local recorder. A correction supersedes a claim without silently deleting its history. |
| Skill declaration | version, requires, maintains, produces, capability, expected cost, verifier reference, applicability | Registry controlled by the owner. Only a separate local binding can supply an implementation. |
| Effective view | world revision, accepted and disputed conditions, budget left, available bindings, policy revision, applicable exclusions | Derived at read time. The current `View` uses one revision across changes. |
| Plan | goal revision, steps, dependency edges, supporting event IDs, expected effects and reserved budget | Disposable. Rebuild from the source records after restart or material change. |
| Receipt | task and attempt ID, view revision, step, predicted and observed outcome, status, charged cost, checker and producer versions | Local execution journal. Deduplicate before applying. Rejections, infrastructure failures and revocations have distinct semantics. |
| Shared claim | format version, attribution, reuse terms, scope, condition, predicted effect, synthetic test, objections and parent IDs | A separate reviewed derivative. Contains no callable, binding, private trace or authority. |

These are target contracts. The [prototype types](../core/orchestration/model.py) and [receipt](../agents/orchestrator/dispatch.py) implement only a subset. Keep repository paths with hyphens as documentation or data locations. Put importable Python in packages with valid module names.

## Ordered implementation

### M0 · Establish the baseline included here

Use Python 3.10+ with SQLite and Git from a reviewed checkout. Run these checks before and after each milestone.

```sh
git status --short --branch
git worktree list
python -B scripts/orchestration_demo.py --check
python -B scripts/orchestration_demo.py --planner fixed --check
python -B research/experiments/skill-transfer/lab/strategy_replay.py --check
python -B research/experiments/skill-transfer/skill-effect-audit/skill_effect_audit.py --check
python -B scripts/check.py
git diff --check
```

Read the [ten cases](../research/experiments/orchestration/README.md). In the last case the fixed control asks for the missing role while the native planner picks a newly registered dictionary reader and confirms `42`. Both controls save two assigned units after the same scoped objection in the earlier case. This is the limit of the finding. Preserve the expected output. If it differs, isolate the first divergent step and report the environment. Do not regenerate the expected file to obtain a pass.

### M1 · First pull request, replay a decision after restart

**Status: implemented for review** in [journal.py](../core/orchestration/journal.py) with [16 tests](../tests/integration/test_journal.py) and `--replay-demo`. See the [core guide](../core/orchestration/README.md) for the schema and limits.

**Depends on M0.** Work on a fresh topic based on the reviewed integration commit. Keep the current in-memory API and add a small private, versioned SQLite journal in `core/orchestration/journal.py`. Use `tests/integration/test_journal.py` and an opt-in `--replay-demo` mode in `scripts/orchestration_demo.py`. Use a temporary directory by default. Leave the existing text skill database, wire schema and historical results untouched.

1. Write a failing test. Record the `007` rejection, destroy the process, and run `042` with the same scope. Compare with a brand-new store, a quantity, another owner and a revised verifier.
2. Add a version field and unique `(owner_scope, task_id, attempt_id)` key. Keep a monotonically increasing revision per owner. In a transaction, compare the expected revision, append the event, debit actual units once and update projected evidence. An exact retry returns the recorded result. A reused ID with different content fails closed. Keep an attempted charge separate from acceptance of stale evidence.
3. Store stable contract references, the original scope and the verifier revision. Rebuild exclusions by replaying observed rejections in order. A timeout, revocation or missing checker carries no evidence against a skill. Replaying history must never dispatch a worker, resurrect a grant or issue a model call.
4. Inject an interruption before commit, a stale second writer and an unknown schema version. Reopen the database. Verify atomicity, no double debit, no partial promotion, no implicit downgrade and no creation of private files in the checkout.
5. Compare uninterrupted and restored outcomes on all ten cases. The warm identifier must still cost 4, the cold one 6 and the quantity 3. A changed verifier or owner must not inherit an old exclusion. Do not treat a single rejection as a universal ban.
6. Add the command, schema, limitations and a synthetic restore example to the [core guide](../core/orchestration/README.md). Run `python -B -m unittest discover -s tests/integration -p test_journal.py -v` and M0. Submit the change for review with the before and after traces. Stop this change at the journal boundary.

### M2 · Derive a task view and justify every selected worker

**Status: implemented for review** in [projection.py](../core/orchestration/projection.py) with [15 tests](../tests/unit/test_projection.py). Full rebuild only. See the profile in the [core guide](../core/orchestration/README.md).

**Depends on M1.** Add `core/orchestration/projection.py` and `tests/unit/test_projection.py`. Convert owner-scoped observations and approved skill versions into `View` plus provenance. Index both fact-to-producers and fact-to-dependent-steps. Expose a structured explanation containing the goal, gap, candidate IDs, support, charge and reason each alternative was excluded. Reuse [planning.py](../core/orchestration/planning.py). Keep the full rebuild as the correctness oracle.

**Acceptance.** Add a compatible reader solely by registration. Remove it, change a disputed prerequisite, alter an unrelated observation and revoke a grant in separate tests. A relevant change must select a new legal route or stop. An unrelated change must give the same decision as a fresh rebuild. Test an unseeded cycle, equal-cost alternatives, stale results and a route that contains a useless step. Only optimize incremental invalidation after profiling the full rebuild.

### M3 · Deliver one local coding task

**Status: implemented for review** in [preview.py](../applications/cli/preview.py) and [fixture.py](../adapters/test_runners/fixture.py) with [12 tests](../tests/integration/test_coding_preview.py). See the [CLI guide](../applications/cli/README.md).

**Depends on M2.** Build `applications/cli/preview.py`, `adapters/test_runners/fixture.py` and `tests/integration/test_coding_preview.py`. Start with invented data in a temporary directory and trusted worker functions. Use the [duplicate-message trial](../core/world-model/trial.py) as the domain example. Ask for a patch preview that preserves two different intentions while suppressing a repeat delivery. Supply two local candidate transformations as data and a separately authored behavioral check. Keep the source trial unchanged.

**Acceptance.** In dry-run mode show the missing evidence, planned changes, permitted workers, budget and stop reason without writing to the project. An approved synthetic run rejects a rule that loses a distinct intention. After the rejection it can choose another candidate and verify it, ask for a distinction or stop with a typed gap. Test cancellation, late completion and exhausted budget. Keep the task input immutable. Do not run arbitrary project code. Real tools require separately reviewed isolation, bounded I/O, resource limits, idempotency and explicit approval for the exact external effect. A view check cannot undo a real write.

### M4 · Learn when to reuse, investigate or abstain

**Status: next.** Evaluation step 2 on the [frozen manifest](../research/benchmarks/skill-transfer-v1/protocol.md) is done on development data. See the [mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md). No single fixed policy wins at every mix, so a learned choice must beat `personal` at low related shares and `shared_6` at high ones. The [design proposal](specifications/reuse-policy.md) awaits owner approval and comes before any code. See the [status page](STATUS.md).

**Depends on M2 and the M3 fixture.** Implement `core/orchestration/policy.py` plus paired tests under `research/experiments/orchestration/`. Before opening any independent cases, freeze the scope keys, update rule, budget accounting and evaluation families described in the [research companion](CLAUDE_ROADMAP.md). Start with a transparent table keyed by skill revision, verifier revision and task features available before the decision. Record support and objections separately. Compare expected benefit and cost with the best development-set fixed rule. Include abstention and one bounded request for a missing fact.

**Acceptance.** Show an unseen sibling with a revised choice and a control where the choice must stay unchanged. Remove the relevant observation, then separately disable updates and graph edges. Report failures as well as wins. If a learned choice cannot beat the matched simpler control, leave it optional. A model may suggest a candidate only under a distinct opt-in budget. Record its cost and test the proposal locally. No model is required to complete M4.

### M5 · Share a finding without sharing the task

**Depends on M1–M3 and a reviewed exchange proposal.** Prepare a versioned data-only claim schema in `protocols/evidence/`, an explicit export preview under `privacy/consent/` and fixtures under `tests/distributed/` and `tests/privacy/`. Begin with two disconnected stores and an owner-carried file. Derive a candidate record from an allowlist and an invented reproducer. Bind approval to the exact reviewed bytes and destination. Reject unknown fields, unsupported versions, missing terms, duplicate conflicts and oversized records. Preserve dissent as a separate linked observation.

**Acceptance.** A publishes one approved synthetic claim. B imports it as untrusted data, chooses an existing local verifier, reproduces or challenges it, and optionally returns a new claim. Verify that A can disagree. Add a third replica, a partition and duplicate deliveries. No implicit execution, permission, promotion, raw prompt or planted private marker may cross the boundary. A byte change requires new consent. Disable all mirrors and replay locally. Two simulated stores test transport only. A claim of independent reproduction requires an independent operator and fixture or implementation.

### M6 · Test the graph's contribution

**Depends on M4, M5 and independently prepared held-out families.** Implement the registered comparison in `research/benchmarks/`. If families are unavailable, finish synthetic harness checks and label the study pending. Keep the original result files read-only. Repeat the same assignments with the following controls.

| Comparison | Hold constant | What changes |
|---|---|---|
| Best fixed schedule vs flexible flat selector | goals, workers, training set, examples and limits | Ability to select a newly registered producer |
| Flat vs linked | identical records, features, counters, grants, compute limits and workers | Access to traversable dependency and evidence edges |
| Frozen vs updating | same initial history, route representation and task order | Permission to learn from earlier eligible outcomes |
| Existing workflow vs personal vs personal plus shared | hardware, personal history, assignment, time and allowed model access | Access to personal or shared experience |

Randomize paired run order, isolate copies, group by project family and freeze test splits before evaluation. Count discovery, retrieval, graph work, verification, failed attempts, model use and review. Report unknown costs explicitly. Keep the high-capability track with permitted model support and the independence track with no model calls separate. Report verified completions over all assignments, abstentions, visible passes that fail hidden checks over visible passes, hidden failures over all assignments, and losses versus the paired control over control successes. Also publish raw counts, family-level uncertainty, latency, total cost per correct result and model-assisted task rate. Report zero denominators as undefined.

At 0, 100 and 500 relevant experiences run the [independence pilot](../research/benchmarks/README.md). At 500, require at least 10 percentage points more independent successes and 10 points fewer assignments using any model compared with personal. Against each baseline allow at most 2 points lost in overall correctness and at most 10% growth in full cost per correct result. **These are proposed thresholds.** If uncertainty is material, collect fresh evidence. A shared-library win alone cannot demonstrate a routing benefit. Stop exchange on any unauthorized disclosure.

### M7 · Decide what deserves deployment

**Depends on M6 for changing defaults.** Keep a fixed or flat fallback when it wins or evidence is inconclusive. Record the decision under `docs/decisions/`. In a fresh offline environment restore a personal graph, inspect and reject a recommendation, switch solvers, revoke a capability, remove every optional package and finish a local task without an account, payment or external service. Require an export and deletion test. Any failure blocks a default change. Publish only owner-approved aggregate results through the project's review process.

## External projects and ownership

Use the [function-level source map](architecture/SOURCE_MAP.md) and [pinned inputs](architecture/source-pins.json) together. This table is the order in which an engineer may need them. A source match is insufficient reason to add a dependency.

| Stage | Inputs | Integration decision |
|---|---|---|
| M0–M2 | SkiROS2, CrashKonijn GOAP, Embabel | Derive contracts, backward producer lookup and a single-step loop independently. Keep the representation, search, permissions and evidence native. |
| M0 and planner regressions | goapauto, GTPyhop | Use the existing optional route adapter and subgoal comparison only. See the [offline probes](../scripts/interop/README.md). No upstream execution engine controls workers. |
| M2–M4 | OntoPlan, Voyager | Use the ideas of scoped world knowledge and a revisable library. Construct hints and proposed skill descriptions as data. Never run imported generated code. |
| M3 and later | PlanSys2 | Study allocation and cancellation when multiple workers compete. Implement a local lease for one step only if concurrency is needed. |
| After a measured runtime gap | Microsoft Agent Framework or LangGraph | Select at most one optional adapter for a scoped team or a resumable runtime. Compare it to the native loop with the same traces, costs and cancellation tests. |
| M5 | SkillClaw and GEP SDK | Restrict to format probes and quarantined adapters. No remote synchronization by default. Keep both Evolver versions excluded and XferAgent as literature only. |

Novo authors maintain the MIT implementation of state resolution, selection, acceptance, learning, consent and cost accounting. Upstream code remains under its own terms. Record the revision, path, notices and proposed changes before copying any upstream code. No contributor rights are reassigned by this plan.

## Coordination and definition of done

The [twelve workstreams](worktrees.md) are ownership areas. Use as few active worktrees as the team needs. Foundation and world model own M1–M2 interfaces. Reasoning and agents integrate planning and dispatch. Learning and causality own M4. Verification and benchmarks can prepare independent fixtures from M0, separate from policy tuning. Privacy and network can prepare negative exchange tests early but cannot enable transport before M5. Desktop owns explanation and cancellation. Papers records limitations and replication. One integrator reviews shared contract changes before parallel branches depend on them.

Each change must include a failing example, a minimal fix, a regression check, the relevant documentation, baseline commands, a statement of data touched and a rollback route. End every handoff with the reviewed SHA, changed paths, passing and skipped checks, strongest remaining counterexample and next unmet gate. Do not rewrite old results, issue external actions, change the license, publish or merge a branch merely because this plan describes a future step.
