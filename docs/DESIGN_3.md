# Design 3.0 · the full design

[What is built](V3.md) · [Status](STATUS.md) · [Architecture blocks](architecture/README.md) · [Engineering plan](ORCHESTRATION_PLAN.md) · [Task board](TASKS.md) · [Migration record](MIGRATION.md) · [Overview](../README.md)

**Public edition, 24 December 2026, of a design dated 23 December 2026.** This page explains what NovoXpertAGI intends to become and why. [V3.md](V3.md) is its companion. It tracks which parts exist in code today. If this page and the code disagree about current behavior, trust the code, its tests and [V3.md](V3.md).

Section numbers match the original design, so a reference such as "section 16" points to the same topic here. Private evidence was removed from this edition. [Section 2](#2-what-the-evidence-changed) says what that means for a reader.

| Label | Meaning on this page |
|---|---|
| **Implemented** | Reachable code with a passing test in this repository. All of it runs on invented data. |
| **Proposed** | Intended. Not built, or built only as a smaller stand-in that the text names. |
| **Unresolved** | A named check, decision or measurement is missing. |

**What this design does not claim.** The repository has no working ERGT reader for code, no seed package, no measured learning gain and no live network. Nothing here shows general intelligence.

**Contents.** [1 What a person keeps](#1-what-each-person-should-keep) · [2 Evidence](#2-what-the-evidence-changed) · [3 First session](#3-the-first-useful-session) · [4 Seed](#4-build-a-useful-starting-brain) · [5 Graph](#5-how-the-graph-comes-into-existence) · [6 Repair](#6-a-correction-must-reach-the-right-decisions) · [7 Skills](#7-how-experience-becomes-a-skill) · [8 One action](#8-the-graph-directs-the-agents) · [9 When to ask](#9-decide-which-question-is-worth-asking) · [10 Learning loop](#10-the-learning-loop-in-operation) · [11 Exchange](#11-a-global-graph-without-a-central-owner) · [12 Limits](#12-computing-and-economic-constraints) · [13 Engineering](#13-engineering-boundaries-and-integration) · [14 Transfer study](#14-the-decisive-transfer-study) · [15 Expansion](#15-how-expansion-decisions-are-made) · [16 90 days](#16-the-first-90-days) · [17 Open questions](#17-open-research-and-evidence-register)

## 1. What each person should keep

A developer pays for a model answer, checks a fix and discovers why it works. The useful result should stay with that developer as a portable lesson. With permission, another person should be able to use the lesson on an unfamiliar problem, even when the teacher and the original publisher are offline.

> **Architecture decision.** ERGT builds the working geometry from observations. A versioned world model keeps the events, evidence and rules that survive scrutiny. The graph selects the next useful action. Its owner sets the limits.

ERGT is the reader. It turns text or code into candidate relations between the things mentioned there. "Working geometry" means those relations for one input, rebuilt for each new observation.

![The decision loop of design 3.0, from an observation to one checked action and back](assets/design-3-loop.svg)

The figure shows the target and marks what runs today. The [architecture page](architecture/README.md#from-observation-to-one-checked-action) puts today's flow beside it.

**The first release.** An offline coding assistant with a populated seed, a private history and three editor actions. Its first useful result is a test that separates a correct fix from a plausible but faulty one. Sharing is voluntary, and a disconnected user should still benefit.

**The order of investment.** Run one end-to-end learning study and build one small local product first. Defer bulk training, fixed hardware purchases and a public network. Distributed general intelligence is a research horizon. Progress is measured now as additional verified work that people complete without a live teacher.

**State.** The planner, dispatcher, private journal, editor preview and a rehearsal of the loop are **Implemented**. The reader for code, the seed and the study are **Proposed**. This page approves no spending, training, publication or deployment.

## 2. What the evidence changed

Three things are easy to confuse: constructing a relation, using it in a proof and keeping it for the next request. Success at one says nothing about the other two. Earlier ERGT work tested them separately and led to the design rules below.

> **Private evidence.** ERGT code, weights, data, results and manuscript are private by owner decision. This edition gives only the resulting design rules. The evidence behind them cannot be reproduced from this repository. Treat each rule as a design choice to test here, not as a published finding.

| Topic | Design rule |
|---|---|
| Path reasoning | Use a path solver to check feasibility, trace replay and reversibility. A hard rule applied at inference is no argument for hard rules in training. |
| Relation reading | Keep geometric reading central, and always compare it with a matched reader that has no edges and with a matched conventional reader. |
| Persistence | Store evidence, events and rules. Persistent changes to geometric weights stay experimental. Restoring a missing event does not count as inducing a rule. |
| Teaching | Recheck protected cases at every promotion. A lesson can add correct answers and new wrong ones at the same time. |
| Transfer | Reward additional correct work and measure the cost of abstention. Fewer errors with fewer answers is not more capability. |

**What stays open.** A new study must first show that the reader understands its input. Only then can architectures be ranked. Keep the reader fixed during a transfer trial. Test direct memory effects on geometry only where the changed quantity can affect a reading.

Public evidence in this repository is separate. It is listed with its limits on the [status page](STATUS.md#measured-so-far-development-evidence-only) and concerns synthetic text operations, invented cases and local checks.

## 3. The first useful session

Start with recurring software faults that show up in small, observable transformations: duplicate handling, preserving order, missing versus empty values and boundary errors. An unfamiliar task is a chance to record evidence or ask a question. Never generalize silently beyond a verified scope.

| Editor action | Contract with the user | State |
|---|---|---|
| Check My Fix | Read the selected change and approved context. Name a condition that could invalidate the fix. Show a minimal check, the predicted outcomes and the cost. Preview before execution. | **Implemented** in two limited forms. The [editor action](../applications/vscode/README.md) makes a static comparison of one file and runs no test. [`check_my_fix`](../core/orchestration/service.py) runs the full contract on [invented receipts](../tests/integration/test_v3_service.py). On real code it is **Proposed**. |
| Remember This | Keep a scoped rule, its evidence, one counterexample and a repeatable check. Label open assumptions. Allow inspection, correction, export and deletion without an account. | The editor saves and forgets one-line reminders ([test](../tests/editor/actions.test.cjs)). [`propose_lesson`](../core/orchestration/service.py) stores a typed lesson as a proposal ([test](../tests/integration/test_v3_service.py)). Both **Implemented**, and not yet connected. Export and deletion of lessons are **Proposed**. |
| Continue Elsewhere | Create a portable handoff with the goal, last change, verified facts, open issue and next check. Preview the exact text, private details excluded by default. | **Implemented** as an editable editor draft and as [`handoff_preview`](../core/orchestration/service.py), with [approval bound to bytes and destination](../tests/privacy/test_export_approval.py). |

### A concrete example

A retry returns the same receipt twice. That leaves the stored balance uncertain. An isolated test starts with 1,000 units, submits an order for 100 and retries it. A correct single effect leaves 900. Replaying the receipt alone cannot prove this.

A second shop issues the same order number for 17 units. If numbering is local to each shop, the two real orders leave 883. If the two messages describe one relayed event, merging may be correct. The next useful observation is who issues the identifiers and when they can be reused.

This walkthrough is **Implemented** with a labelled fixture reader in place of ERGT:

```sh
python -B applications/cli/v3.py check --execute --implementation none
```

A successful check should become a reusable local record. When the identifier policy changes, the earlier assurance stops applying. The next session should show the changed assumption and offer a focused retest. Suspending the decision when the contract is withdrawn is **Implemented** ([`contract_in_world`](../core/orchestration/service.py), [test](../tests/integration/test_v3_service.py)). Offering the retest in the editor is **Proposed**.

> **Scope of the demonstration.** The example is public and contains its own solution. Use it for walkthroughs only. The blind learning trial needs a problem written by someone else.

## 4. Build a useful starting brain

**State: Proposed.** No seed package and no domain reader exist. The initial build is meant to be funded once, within a limit. Every installation then receives a compatible reader and a populated knowledge package. Another maintainer must be able to rebuild the release from inputs they can obtain and are allowed to use.

There are two separate outputs.

- **Domain reader.** Train an ERGT reader on limited software episodes. Supervise source spans, roles, types, directed bindings, null relations, guards, expected effects and missing information. Keep equal identifiers separate from equal identity. Set confidence thresholds on development cases only. Earlier ERGT models stay reference models for their own tasks and are never relabelled as a software reader.
- **Seed package.** Derive reviewed events, typed rules, reusable checks and counterexamples from eligible material. Include the reader, tokenizer, schema, source manifest, scope definitions, verifier versions, shard index, evaluation summary, build recipe and rollback reference.

| Phase | Proposed allocation and boundary |
|---|---|
| Initial audit | Review 80 candidate coding examples and 20 independent controls. Label at least 20 twice. Track permission, yield, reviewer time and which conditions can be observed. Exclude this set from final scoring. |
| Reader and seed | If the audit succeeds, use about 1,000 of at most 2,000 additional parent episodes for domain training and public starting knowledge. Keep family boundaries intact. |
| Acquisition | Reserve about 400 separate episodes that may teach new combinations after the reader and seed are frozen. None may enter their build. |
| Development and evaluation | Reserve about 300 for development and 300 sealed for evaluation. A smaller study reports feasibility only. |

Begin with a narrow, reviewed slice of OpenCodeInstruct and independent contrasts. Keep StarCoder2 self-instruction material in reserve. Defer a second domain such as mathematics until code transfer replicates. Rerun supplied examples against independent expectations, and record the source and permitted use of each artifact. The [study protocol](../research/benchmarks/v3-transfer-v1/protocol.md) freezes the audit rules and the source list. **Unresolved:** no record has been audited and license review is pending ([T20](TASKS.md)).

> **First gate.** A source with many answers but few observable distinctions can be an expensive training input. Measure the cost per distinct, verifiable lesson before expanding.

## 5. How the graph comes into existence

The graph is not drawn by hand and is not stored as one finished object. It is built from evidence each time it is needed. A new observation starts as authorized text, code spans or recorded behavior. The seed supplies earlier evidence. The reader builds the local relations. A database index can suggest relevant records, but a match never proves a relation.

### A reproducible projection

Let S be the public seed, J the private journal and P the owner-approved peer records. Let v identify the reader, schema and policy versions. At revision t, assemble a scoped set D(t) from S, J and P after applying withdrawals and access restrictions.

> **Proposed computation**
>
> G[i] = ERGT(v, observations[i])
>
> E[i] = Admit(v, G[i], bindings[i], evidence[i])
>
> W(t) = Project(v, {E[i]}, verified bridges, rules, goals, evidence from D(t))

In words: read each region, decide what may enter under which scope, then rebuild the view a task needs.

| Stage | Responsibility | State |
|---|---|---|
| Read a region | Preserve token identities and positions. Keep alternatives, role scores and source coordinates. Keep dense pair tensors transient. | The boundary is **Implemented**: [`ErgtReader`, `parse_reading`](../core/orchestration/reader.py), [contract](specifications/reader-port.md), [tests](../tests/unit/test_reader.py). A working ERGT reader for code is **Unresolved**. |
| Admit an event | Apply a domain contract for reading and admission. Define and validate the software contract explicitly. | [`World.admit`](../core/orchestration/world.py) checks identity, provenance, withdrawals and conflicts ([tests](../tests/integration/test_world.py)). **Implemented**. The service stores a summary of a reading, not one event per relation. A software admission contract is **Proposed**. |
| Connect regions | Propose candidates by typed identifiers, scopes, conditions and optional similarity. Use a bounded joint read of anchors and evidence to establish identity. Keep alternatives apart while identity is uncertain. | An ambiguous binding stays unresolved and leads to a question for the owner ([test](../tests/integration/test_v3_service.py)). **Implemented**. Joint reads across regions are **Proposed**. |
| Build a working view | Load only the regions a task needs. Carry preconditions, provenance and disputes into planning. Cache only results that can be rebuilt. | [`project_view`](../core/orchestration/projection.py) and [`World.project`](../core/orchestration/world.py) rebuild from records ([tests](../tests/unit/test_projection.py)). **Implemented**. Region loading and a versioned cache are **Proposed**. |

**Who may act as the reader today.** `FixtureReader` is a test double. `ErgtReader` looks for a private local install and reports a precise status when it is absent. It never falls back to the fixture. A [non-learned baseline](../adapters/readers/ast_baseline.py) recognizes one Python duplicate-filter shape ([tests](../tests/unit/test_ast_reader.py)). It is not ERGT and learns nothing. The three-action service does not use it for decisions about code.

When the reader changes, the journal must hold the evidence needed to build new projections, where retention permits. Mark records that cannot be reproduced for review. Never compare raw scores from separately normalized regions as if they shared one scale.

## 6. A correction must reach the right decisions

The world model holds more than facts. It should record when each fact applies and which conclusions used it. The authoritative history is a versioned journal. The live graph is a projection of that history.

| Record | Required meaning |
|---|---|
| Observation and event | Identity, origin, revision, actor, operation, target, before and after state, context and a reference to the reading. Prediction and observation stay separate. |
| Evidence and rule | Supporting or opposing witness, independence, scope, time, verifier and version. A rule states typed variables, preconditions, effect, exceptions, dependencies and a replay recipe. |
| Goal and decision | Observable success, alternatives, missing premises, selected action, consumed inputs, remaining resources, permissions, outcome and the reason for abstaining. |

These are target records. The [world journal](../core/orchestration/world.py) implements a smaller set: a stable key with a content digest, kind, scope, state, provenance and a withdrawal floor. The older [decision journal](../core/orchestration/journal.py) stays authoritative for execution attempts.

### One coherent path

Carry bindings, versions, time intervals, permissions and remaining resources through every step. The conditions of the whole route must hold together. Three edges valid in versions {1,2}, {2,3} and {1,3} overlap in pairs but share no common version, so no path may combine them. Crossing versions needs an explicit migration with evidence.

The version rule is **Implemented** for version sets that the caller declares: [`joint_versions`](../core/orchestration/service.py), [`test_route_needs_one_joint_version`](../tests/integration/test_v3_service.py). Carrying versions and time intervals on every edge is **Proposed**.

### Repair procedure

| Step | State |
|---|---|
| 1. Record an addition, correction or withdrawal. Replace the contribution from the same lineage. Preserve an objection from an independent source. | **Implemented**: [`World.withdraw`, `World.project`](../core/orchestration/world.py), [`Withdrawal`](../tests/integration/test_world.py). |
| 2. Find earlier dependents and newly possible matches. Rebuild affected regions and joins. After a deletion or cost increase, reconsider competing predecessors. Stop when all consumed outputs are unchanged. | **Proposed**. Today every view is rebuilt in full. A withdrawn contract blocks the decision that needs it, but the world journal keeps no general index of dependents. |
| 3. Recheck affected decisions and protected cases before promotion. Mark unfinished work stale and exclude it from automatic use. | A stale plan is refused at dispatch. **Implemented** in [`dispatch`](../agents/orchestrator/dispatch.py), [test](../tests/integration/test_dispatch.py). Protected-case rechecks are **Proposed**. |
| 4. Compare sampled repairs with clean reconstruction. Check against external truth separately, because both projections can agree on the same error. | The decision journal is audited against a full replay ([tests](../tests/integration/test_journal.py)). **Implemented**. There is no incremental repair to compare yet. |

> **Cost limit.** A widely shared identifier or a reader change can trigger a large repair. Report touched regions, recomputed regions, queue time and memory. Always keep a full-rebuild path.

## 7. How experience becomes a skill

The first learning mechanism changes what the system can do while its reader stays fixed. A lesson is useful when it predicts behavior on a new case and survives a serious attempt to disprove it.

1. Group episodes by predicted effect and compatible roles. Include failures. Align operations across renamed inputs and find which conditions varied.
2. Build a small set of rival explanations from a bounded vocabulary of reviewed operations, such as select, compare, group, count, preserve order and test a boundary.
3. Generate the cheapest case where the rivals predict different outcomes. Get the expected behavior from an independent contract, test or local observation.
4. Keep the simplest candidate that predicts fresh cases and survives counterexamples. Record exceptions and one case where it must abstain. Call a causal explanation hypothetical until an intervention or a specification supports it.

**State.** Step 3 has a small **Implemented** form. [`discriminating_case`](../core/orchestration/learning.py) picks the cheapest separating case from a supplied list for two named rivals ([test](../tests/integration/test_v3_service.py)). Steps 1, 2 and 4 are **Proposed**. The rehearsal compares three rival rules written by hand. No rule has been induced.

| State of a lesson | Permitted use | In code today |
|---|---|---|
| Proposed | Keep an observation, idea or teacher suggestion. Inspect it and suggest a test. | `proposed` in the [world journal](../core/orchestration/world.py) |
| Locally supported | Recommend within the tested scope after a trusted positive and a distinguishing negative or boundary case. Show limitations. | `supported`. [`World.promote`](../core/orchestration/world.py) requires a cited record from a different origin. It does not judge that record's content or require a negative case. |
| Independently reproduced | A separate check or implementation reproduces the effect. A recipient still checks applicability and selects a trust policy. | **Proposed** as a separate state |
| Disputed or withdrawn | Suspend dependent automatic use. Keep the disagreement and an authorized reference to the earlier state. Recompute after revision or deletion. | `disputed` for conflicting content under one key, and a floor for withdrawal. Recomputing all dependents is **Proposed**. |

**When the vocabulary is too small.** Repeated unexplained results go to an unresolved queue. Propose a new predicate only with an observable definition, a contrasting pair and a separate test. A new primitive with executable behavior needs review and a versioned release. Until then, keep the unexplained observation. **Proposed.**

> **Claim discipline.** Score four things separately: restoring a fact, recovering an existing rule, inducing a new rule and composing two known rules. A complete answer from a teacher can help a user without counting as autonomous induction.

## 8. The graph directs the agents

A goal describes an observable outcome. Each tool states the typed inputs it needs, the observations or changes it can produce, its cost, permissions and failure modes. The planner works backward from the goal to find missing conditions and forward from current evidence to check feasibility. It then chooses **one action**, and every result returns to the journal before the next plan.

| State of the world | Feasible response |
|---|---|
| A checked skill applies | Preview its predicted effect and use a local worker if the owner has authorized it. |
| An entity or relation is doubtful | Ask the reader to revisit the smallest permitted span. Compare a competing binding in a temporary view. |
| Two routes disagree | Ask a verification worker for the smallest local test on which the predictions differ. |
| General knowledge is missing | Offer a teacher question only if the answer can be checked within the owner's limits. |
| A private fact is missing | Consult approved local material, ask the owner or defer. A remote teacher cannot establish a private fact. |
| No safe route remains | Explain the unresolved condition. Save the next useful observation and stop. |

Selection depends on the live graph. The planner keeps competing routes, discards those with incompatible conditions and picks a feasible next step. An independent supervisor checks permission, cost and the current revision immediately before execution.

| Behavior | State |
|---|---|
| Backward gap search, bounded forward search and route validation | **Implemented**: [`project`, `decide`, `validate`](../core/orchestration/planning.py), [tests](../tests/unit/test_planning.py) |
| One step at a time, with the live view checked again before the worker runs and before its reply is accepted | **Implemented**: [`dispatch`](../agents/orchestrator/dispatch.py), [`test_revoked_authority_dispatches_nothing_and_drops_a_late_reply`](../tests/integration/test_v3_service.py) |
| A missing tool changes the plan, and a private balance is never sought from a teacher | **Implemented**: [`test_planner_responds_to_a_changed_world`](../tests/integration/test_v3_service.py) |
| Record the observation before planning again | **Implemented**: [`Outcome.recorded_before_replan`](../core/orchestration/service.py), [tests](../tests/integration/test_v3_service.py) |
| A targeted reread of one span, or a verification worker chosen for a disagreement | **Proposed** |

**Where exactness ends.** Use an exact bounded solver when the domain gives a valid finite state, a documented composition law and resource limits. For general software planning, report the alternatives explored, the search limits and the remaining uncertainty. No global optimum is implied.

> **Orchestration test.** Hide a tool, change a cost and introduce contradictory evidence. Compare the new plans with a fixed dispatcher that has identical tools. A gain means better verified outcomes, or less work at the same quality, including cases where no action is justified. **Unresolved:** this has been exercised on hand-written cases only.

## 9. Decide which question is worth asking

A trace shows which records led to a decision. It narrows the search for a cause but does not name the cause. Diagnose before spending anything.

| Candidate cause | Intervention and stopping rule |
|---|---|
| Misread fact or identity | Substitute an alternative reading in a temporary copy. If the answer changes, inspect the source or request a relation check. A small score margin is a clue that needs calibration. |
| Missing evidence or retrieval | Check for stale data, an excluded shard, a scope mismatch or an exhausted search. Verify local facts before proposing a general rule. |
| Missing composition | Hold the readings fixed. Find the smallest missing condition that would separate two routes. Request a hypothetical contrast or counterexample. |
| Valid ambiguity or unknown concept | State both outcomes and ask for the specific missing observation. Log a new candidate concept when current types cannot express it. |

**State.** [`diagnose`](../core/orchestration/learning.py) lists candidate causes in a fixed order, and [`draft_question`](../core/orchestration/learning.py) sends a private gap to the owner, never to a teacher. Both are **Implemented** ([tests](../tests/integration/test_v3_service.py)). They read signals supplied by the caller, and the service does not call them yet. Substituting a reading in a temporary view is **Proposed**. A [test](../tests/integration/test_causality.py) changes one binding or one rule at a time on invented data.

### Two reasons to ask

**Service.** Estimate the number of independent goals helped, times the expected reduction in errors or needless abstentions. Discount questions that cannot be answered. Divide by the expected cost of asking and verifying. Start with transparent counts and learn estimates only from verified outcomes. [`question_priority`](../core/orchestration/learning.py) is this formula, **Implemented** without learned estimates.

**Exploration.** Reserve a small, configurable share of an approved research budget for rare rule families and surprising successes. Start at 10% in the study. On user machines it stays off unless selected. The off default is **Implemented** as a constant. The policy is **Proposed**.

Questions can be chosen from the decision trace or from how often a rule is needed. Neither is assumed to be better. The [transfer study](#14-the-decisive-transfer-study) must compare both with a combined policy.

> **The default teacher budget is zero.** When the owner enables a teacher, start with one question per unresolved gap. Prefer a local check. Stop when the answer cannot be verified, disclosure is not allowed, the decision is settled or the budget is spent.

## 10. The learning loop in operation

This invented example shows one full turn. Two records share a sequence number.

- **Observation.** Two explanations fit. In one world a sender retries a message. In the other it reuses a number after restarting.
- **Diagnosis.** If the reader misses the restart, a perfect rule about restarts cannot change the decision. Settle the reading first.
- **Proposed teacher question.** "Give a minimal observable difference between a retransmission and reuse of a sequence number after a restart. Give one example where that observation would be insufficient."
- **Local check.** Look in an approved trace or test fixture for the issuing session. Check whether IDs survive a restart. If the session is absent, keep both explanations. A teacher's suggestion does not decide the local contract.
- **Lesson.** When local evidence shows that numbering restarts per session, include the verified session boundary in the duplicate key. Keep a control where identifiers are unique across sessions. Verify before sharing, and withdraw the lesson if the contract changes.

**State.** A scripted local teacher can be consulted once under a positive budget. Its reply is stored as a proposal and changes no decision: [`ask_local_teacher`](../core/orchestration/learning.py), [`test_teacher_stays_local_and_a_reply_is_inert`](../tests/integration/test_v3_service.py). **Implemented**. A real teacher and the closed loop from question to promoted rule are **Proposed**.

| Timescale | What changes and how to reverse it | State |
|---|---|---|
| Immediately | Store a local observation, update the hypothesis state and invalidate affected decisions. A newer observation can reverse the change. | **Implemented** for the rehearsal case |
| After verification | Promote a guarded rule or skill. Rebuild affected views and replay protected cases. Withdraw by origin and revision without deleting independent support. | Promotion and withdrawal of a record are **Implemented**. Guarded rules and protected replays are **Proposed**. |
| At a reader release | Train a candidate on verified reading failures and positive labels. Compare old and new readers on sealed families. Migrate compatible records, keep a rollback and document what must be recomputed. | **Proposed** |

> **Negative evidence has a scope.** When a source cannot answer, store "unknown to this source at this revision." Only independent evidence can support "invalid under these conditions." Retry when relevant evidence changes. Today the empty reply is reported as `unknown_to_source` but not stored.

## 11. A global graph without a central owner

Each node keeps the public knowledge it chooses, a private journal and reviewed peer contributions. The shared graph is the set of claims that participants can exchange, reconstruct and challenge. Nodes can disagree about scope or trust and keep working.

| Boundary | Contract | State |
|---|---|---|
| Personal | Keep raw projects, prompts, hidden tests, identifiers and model replies private by default. Explain what is kept. Support offline inspection, correction, export and deletion. | Local stores are **Implemented**. Journal export and deletion are **Proposed**. |
| Proposed export | Generate a minimal declarative lesson with typed variables, guards, predicted effect, counterexample, provenance, dependencies and replay instructions. Show the exact payload and destination. Require owner approval and permitted use. | [`preview`, `prepare`](../core/orchestration/exchange.py) with a smaller field set and exact approval ([tests](../tests/privacy/test_exchange_privacy.py)). **Implemented**. The full lesson format is **Proposed**. |
| Distribution | Use portable versioned records, content identifiers, publisher signatures and independent mirrors. Start with files or Git. A public registry is optional. No private query is broadcast. | **Proposed**. There is no signature, transport or registry. |
| Recipient | Check format, origin, dependencies, version and size. Quarantine unverified records. Rebuild bindings through the local reader and run an independent check before promotion. | [`Recipient.receive`, `Recipient.review`](../core/orchestration/exchange.py) quarantine a record until the recipient's own check returns `True` ([tests](../tests/integration/test_exchange.py)). **Implemented**. Rebuilding through a reader, and limits on size and dependencies, are **Proposed**. |
| Disagreement | Keep separate lineages. A hundred copies of one finding remain one source. Apply scoped withdrawal and flag stale dependents. Handle late arrivals and an offline node that returns with older state. | Separate lineages, early and late withdrawals and stale replays are **Implemented** ([tests](../tests/integration/test_exchange.py)). Recognizing copies republished under another name is **Proposed**. |

**Authority.** A publisher signature would identify a source. It grants no tool privileges. Peer lessons contain no executable payloads. New weights and native operations need a separate reviewed software release. Text from other nodes is untrusted evidence. An owner can remove local copies, but material already distributed can persist elsewhere.

**Terms.** Keep the project core under MIT. Track the terms for ERGT source, weights, datasets, verifier code and contributed material separately. Make the seed builder, defaults, trust policies and decision criteria open to inspection and replacement. Offline use, migration and local export never need an account or subscription.

> **Founder exit test (Proposed).** With founder services disconnected, two users install from an independent copy, exchange a lesson and process a withdrawal. An unaffiliated maintainer also builds a compatible successor from permitted materials and migrates an existing private journal.

## 12. Computing and economic constraints

Founder resources would cover source review, the first reader and the seed package. Users get a local CPU path and small domain shards. Optional hosting, verification or support can fund maintenance. The offline core must survive the loss of those services. The figures below are starting proposals, not measurements.

| Location | Initial proposal |
|---|---|
| Data review | Use an existing CPU host. Measure reviewer time, positive examples per relation, distinct usable rules and cost per verified contrast. Settle labelling questions before a larger run. |
| Initial build | Plan around 8 to 16 CPU cores, 32 to 64 GiB RAM and 100 GiB free SSD for a small pilot. If a GPU trial becomes justified, profile 100 realistic steps on one rented accelerator before choosing capacity. |
| Developer machine | One on-demand CPU worker with a 512 MiB soft target, cancellation, no background training and no routine external traffic. Measure total added memory, including the editor and child processes. |
| Local checks | Use disposable isolated workers with selected inputs, no network, no inherited credentials and limits on CPU, time, memory, disk and output. Never run an unreviewed peer binary. |

**State.** The editor starts one short-lived worker per request with a time limit, the rehearsal command can be cancelled, and a private reader runs as a separate process with a timeout and a reduced environment ([reader tests](../tests/unit/test_reader.py), [editor tests](../tests/editor/actions.test.cjs)). **Implemented**. Neither is a sandbox. Isolated workers are **Proposed**. The memory of the rehearsal worker with the fixture reader is on the [status page](STATUS.md#measured-so-far-development-evidence-only). It says nothing about a real reader.

Splitting an input into regions can lower memory and still leave the CPU cost high. Small requests could even get slower. Calibrate for the actual reader and device, offer previews first, leave deeper checks to an explicit request and reduce the authorized scope under load.

**A cost test that matters to the user.** Measure the recurring cost per independently verified outcome. Include local verification, human review, failed queries, tokens, distribution and maintenance. Spread setup cost only after observing a saving at comparable quality. Track time, cash, energy and external dependence separately. If remote energy is unknown, say so.

> **Unresolved sizing.** No minimum GPU, guaranteed laptop memory, total energy saving or break-even date has been established. Those claims need measurements on the actual software workload.

## 13. Engineering boundaries and integration

The current project stays usable while the learning path is built. The design first named illustrative folders. The work landed in existing packages, and no directory was renamed.

| Named in the design | Actual location | Responsibility and first acceptance test | State |
|---|---|---|---|
| `research/seed` | [v3-transfer-v1](../research/benchmarks/v3-transfer-v1/protocol.md) | Pin source manifests, labels, partitions and build recipes. Rebuild a seed without access to sealed families or donor lessons. | Frozen protocol only. Seed **Proposed**. |
| `core/geometry` | [reader.py](../core/orchestration/reader.py) | Run the versioned reader and propose scoped events. Detect an ambiguous binding. | Boundary **Implemented** |
| `core/world` | [world.py](../core/orchestration/world.py), [journal.py](../core/orchestration/journal.py), [projection.py](../core/orchestration/projection.py) | Rebuild, retract and reproduce the current state without importing raw private projects. | **Implemented** on invented data |
| `core/skills` | none | Induce small declarative rules over reviewed primitives. Reject a rule that fails a withheld boundary case. | **Proposed** |
| `core/orchestration` | [service.py](../core/orchestration/service.py), [planning.py](../core/orchestration/planning.py), [dispatch.py](../agents/orchestrator/dispatch.py) | Select one step supported by the graph. Recheck permission at execution and replan after the observation. | **Implemented** for one case |
| `core/learning` | [learning.py](../core/orchestration/learning.py) | Diagnose gaps, route questions and track verified gains, rejected answers and spending. Make zero external calls in offline mode. | Diagnosis and drafts **Implemented**. Tracking **Proposed**. |
| `core/exchange` | [exchange.py](../core/orchestration/exchange.py) | Package data-only lessons. Test wrong scope, duplicate lineage, out-of-order withdrawal, stale state and incompatible versions. | Local seam **Implemented** |
| `apps/cli`, `apps/vscode` | [v3.py](../applications/cli/v3.py), [applications/vscode](../applications/vscode/README.md) | Share one engine. Reproduce a decision in the CLI. Show a reviewable preview, progress, cost, cancellation and local export. | Shared rehearsal route **Implemented** ([test](../tests/integration/test_v3_service.py)) |

**Stable interfaces.** A read produces proposed events and alternatives. Admission produces a scoped decision with evidence. Planning produces one action and a reason. Execution produces an observation. Revision writes a new state and invalidates dependents. Exchange consumes only an approved record. A [test](../tests/reproducibility/test_v3_modularity.py) checks which lane may import which.

> **Migration rule.** Work on an isolated branch. Keep earlier experiments reproducible. Update architecture, contributor guidance and roadmap together. Keep the previous reader and export format until a recovery test passes. The [migration record](MIGRATION.md) holds the decisions.

## 14. The decisive transfer study

**State: Proposed.** The [protocol](../research/benchmarks/v3-transfer-v1/protocol.md) is frozen, no data exists and no trial has run.

A donor must learn something that a fresh recipient can use. The teacher may offer one distinguishing observation. The system has to infer, test and transfer the rule itself.

**Preparation.** An independent evaluator chooses a family of software problems outside the published examples. Freeze the reader, seed, primitives, data partitions, prompt templates, budgets and metrics. Inspect the seed, labels, prompts and tools for the target rule. Document any doubt about earlier exposure. Register success and stop criteria before scoring.

**Donor A.** A meets a failure and records rival explanations. Compare trace-based, frequency-based and combined question selection with equal access and cost. Include local testing, no new teaching and a generic question as controls. For the induction trial, allow at most one teacher reply containing a contrast or observation. A complete supplied rule counts separately as assistance. A must derive a guard, an effect and an exception, then check them against a separate expectation and a case where the rivals disagree. The owner reviews the minimal export. Failed acquisitions stay in the denominator.

**Offline recipient B.** Start from separate clean states. B has no teacher, founder service or donor history. Vary identifiers, language, task layout and exception conditions. Include an unseen composition, an irrelevant lesson, conflicting evidence and cases where no answer is justified. Repeat after withdrawing the lesson. Test retention after unrelated updates.

| Comparison | Effect being isolated |
|---|---|
| No lesson, test plus retrieval, ordinary typed rules, induced lesson | Do recipients gain more than an existing test or a simple memory provides? Include constant answers and unconditional application where relevant. |
| Same reader, different planners | Does the graph choose better observations and actions with identical tools? |
| Same raw input and solver, different readers | Does geometric reading improve relation recovery, independent solves or cost? Include a matched no-edge reader and a matched conventional reader. |

> **A credible success** needs a recipient gain on independent cases, respect for exceptions, acceptable cost and a defensible account of why the gain occurred. Recovering an entry that already existed in a table is a separate result.

## 15. How expansion decisions are made

**State: Proposed.** The primary outcome is the fraction of **all assigned tasks** solved correctly, with independent verification and no live teacher at the recipient. An unanswered task stays in the denominator. Correct abstention on unsupported tasks is scored separately.

| Measure | Reporting rule |
|---|---|
| Capability | Report unaided completion and best assisted completion under a fixed budget. Count timeouts, unsupported inputs, failed acquisitions and missing outcomes. Show paired gains and losses. |
| Reliability | Report coverage, wrong accepted answers among all answers and false positives among unsupported tasks. Compare at matched coverage. Report severe failures separately. |
| Question quality | Report correct cause identification, answerability, verified net repairs per question and total cost. Report pooled cases and equal rule weights. Tune no threshold on the final panel. |
| Geometry | Count exact graph recovery, relation recall, wrong merges, wrong directions, missed exceptions and changes to the decisive route. Compare incremental state with clean reconstruction and independent truth. |
| User value | Evaluate consecutive real tasks, including unsupported work. Compare with the team's own tests and handoff. Measure time saved, review burden, later voluntary use, release consent and gains after redaction. |

**Proposed advancement criteria.** Target at least five percentage points more independent completion than the strongest matched simple method. Accept at most one point lost in assisted completion and at most one point more in the agreed false-acceptance measure. Fix denominators, matched coverage and severity classes in advance. Resolve any protected failure involving disclosure, unauthorized action, wrong-scope use or withdrawal before release.

Use independent problem families and projects as sampling units. Compare paired outcomes with 95% intervals. Repeated seeds measure variation on the same examples and do not add independent evidence. Require a positive benefit and compliance with the loss margins. If uncertainty is too large or harms are rare, expand the independent evaluation before making a release claim.

> **Where to invest.** Personal value alone supports a local tool. Transfer shared across engines supports interoperability. An ERGT advantage in reading supports the reader. Broader autonomy needs evidence of new composition, error discovery and sustained gains across domains.

## 16. The first 90 days

**State: Proposed.** This is a sequence for a small team, not a calendar in force. Evidence decides when to advance. The [task board](TASKS.md) holds the tasks people can take now.

| Period and owner | Deliverable and decision |
|---|---|
| Days 1–10 · evidence lead | Reconcile existing counts and the origin of templates. Check supervision labels, their direction, missing predicates and recall per relation. Audit 100 records and freeze the first test. No GPU run is needed. |
| Days 11–25 · reader lead | Establish a small learnability control. Check a labelled batch, known positives and realistic development cases. Keep the original reading gate for the earlier comparison. Diagnose failures before scaling. |
| Days 26–40 · core team | Build the bounded domain reader, initial seed and journal only when data supports them. Deliver one complete local check and a portable handoff. Replay, revise and retract it. |
| Days 41–55 · learning lead | Connect failure diagnosis, one authorized question, independent verification and induction. Measure unanswerable questions and the regressions that new rules expose. |
| Days 56–70 · product team | Connect graph-driven dispatch to the CLI and editor. Deliver three local actions. Run the offline, privacy, permission, resource and cancellation checks. |
| Days 71–90 · independent reviewer | Run the blind donor and recipient study, offline withdrawal and the founder exit exercise. Compare with simple alternatives. Record what to ship, repair, repeat or retire. |

Parts of days 26 to 40 and 56 to 70 were rehearsed early on invented data: the journal, a complete local check, a handoff and the shared CLI and editor route. The audit in the first row has not started, so no later research stage is unlocked.

**Exit from phase one.** A user gets value without joining a network. A second participant can inspect a proposed lesson, assess it locally and withdraw it. A maintainer can explain every decision and admit missing evidence.

**First work package.** A reconciled evidence ledger, the 100-record audit, a typed observation and rule contract, a frozen transfer protocol and one reproducible private case. A large training run is not a prerequisite.

## 17. Open research and evidence register

The long-term ambition is distributed general intelligence under user control. The project earns progress toward it by learning in unfamiliar conditions, detecting mistaken beliefs and transferring useful abstractions with less repeated computation. All four questions below are **Unresolved** and follow the first successful transfer.

| Question | What would change the architecture |
|---|---|
| Can geometry learn directly? | In a reader where edge features affect binding, compare a persistent geometric update, a stored event or rule and an unchanged reread, using the same evidence. Promote direct updates only if unseen readings improve and updates stay bounded and reversible. |
| Can the system expand its concepts? | Withhold a condition outside the existing schema. Test discovery of an observable predicate, a contrasting case and an independent check. Track which parts humans or teachers supplied. |
| Can skills compose beyond one domain? | After independent software replication, test a second domain with a different verifier. Freeze the mechanisms for diagnosis, induction and withdrawal. Document the engineering that transfer required. |
| Can the network stay independent? | Test alternative publishers, incompatible revisions and trust policies chosen by owners. Measure whether more independent contributors increase recipient value after verification and maintenance costs. |

**Evidence register.** The source design cites private ERGT records. They are not listed here because no reader of this repository could check them. No public claim may rest on them. Evidence that anyone can rerun is on the [status page](STATUS.md) and in the [migration record](MIGRATION.md).

> **Version boundary.** The data plan, budget, comparison margins and timetable are proposals. None shows that the system has achieved autonomous learning or general intelligence.
