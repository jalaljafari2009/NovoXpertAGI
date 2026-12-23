# NovoXpertAGI architecture

[Design 3.0](../DESIGN_3.md) · [What is built](../V3.md) · [Orchestration plan](../ORCHESTRATION_PLAN.md) · [Technical paper](../../research/papers/architecture.md) · [Shared skills blueprint](../blueprints/shared-skills.md) · [Source map](SOURCE_MAP.md) · [Worktrees](../worktrees.md)

**This page shows how the parts fit together.** The [full design](../DESIGN_3.md) gives the reasons. [V3.md](../V3.md) tracks what is built. **Implemented** means code with a passing test, on invented data. **Proposed** means intended. **Unresolved** means a named check or part is missing.

A personal node reads an observation, keeps the evidence and chooses one useful next action within limits set by its owner. It checks what actually happened before choosing again. With permission, it can share a scoped lesson for another node to test. Each recipient decides which records to keep and which evidence to trust. A global graph would emerge from these overlapping collections, without a central owner.

## From observation to one checked action

![The decision loop of design 3.0, from an observation to one checked action and back](../assets/design-3-loop.svg)

### Target flow (Proposed as a whole)

```mermaid
flowchart TD
    O["1 Observation: approved text, code or behavior"] --> G["2 Geometry: ERGT proposes relations and alternatives"]
    G --> A["3 Scoped admission: identity, evidence, version, withdrawal"]
    S["Seed and approved peer records"] --> A
    A --> W["World model: versioned history and rebuilt view"]
    W --> P["4 Planning: find the gap, choose one action"]
    P -->|No safe route| H["Explain the gap, ask the owner or stop"]
    P --> C["5 Independent permission check: grant, cost, revision"]
    C -->|Refused or stale| P
    C --> X["6 One observed action"]
    X --> O
    W --> E["7 Exchange: owner approves exact bytes"]
    E --> Q["Recipient quarantines and checks locally"]
```

### Current flow (Implemented on invented receipts)

```mermaid
flowchart TD
    O["1 Invented receipts"] --> G["2 FixtureReader, labelled fixture"]
    G -->|No usable reading| B["Blocked with a precise status"]
    G --> A["3 World.admit stores a summary as a proposal"]
    G --> R["Rival rules written by hand predict balances"]
    R --> P["4 M0 planner chooses one step"]
    P -->|Missing identity, route or version| H["Ask the owner or abstain"]
    P --> C["5 M0 dispatcher rechecks the live view"]
    C -->|Refused or stale| B
    C --> X["6 One read-only balance inspection"]
    X --> J["World.admit stores the observation"]
    J --> K["Plan again and compare with each rule"]
```

Exchange is a separate local module today. The current flow does not call it.

| Stage | Design 3.0 target | Today | Code and test |
|---|---|---|---|
| 1 Observation | Authorized text, code spans or recorded behavior | **Implemented** for a bounded text region. The rehearsal uses invented receipts. The editor preview reads one selected file through a separate static check. | [`Region`](../../core/orchestration/reader.py), [test](../../tests/unit/test_reader.py) |
| 2 Geometry | ERGT builds directed relations and keeps alternatives | Boundary **Implemented**. An ERGT reader for code is **Unresolved**. The fixture is a test double, and the [AST baseline](../../adapters/readers/ast_baseline.py) is a non-learned rule for one Python shape. | [`ErgtReader`](../../core/orchestration/reader.py), [test](../../tests/unit/test_reader.py) |
| 3 Scoped admission | Events enter with scope, evidence and version | **Implemented** for stable keys, provenance, conflicts and withdrawal floors. One event per relation is **Proposed**. | [`World.admit`](../../core/orchestration/world.py), [test](../../tests/integration/test_world.py) |
| 4 Planning | One action chosen from the live graph | **Implemented** over a finite set of declared facts and skills. The rehearsal supplies the facts itself and does not derive them from the world projection. | [`decide`](../../core/orchestration/planning.py), [test](../../tests/unit/test_planning.py) |
| 5 Permission check | A separate supervisor checks grant, cost and revision immediately before execution | **Implemented** before the worker runs and again before its reply is accepted. | [`dispatch`](../../agents/orchestrator/dispatch.py), [test](../../tests/integration/test_dispatch.py) |
| 6 One observed action | The result is recorded before the next plan | **Implemented** for one trusted local worker. Isolation is **Proposed**. | [`check_my_fix`](../../core/orchestration/service.py), [test](../../tests/integration/test_v3_service.py) |
| 7 Exchange | Portable lessons, quarantine, local check, withdrawal | Local data-only seam **Implemented**. Transport and signatures are **Proposed**. | [`prepare`, `Recipient`](../../core/orchestration/exchange.py), [test](../../tests/integration/test_exchange.py) |

Two older routes stay unchanged. The [M1 journal](../../core/orchestration/journal.py) remains the record of execution attempts, and the [M2 projection](../../core/orchestration/projection.py) derives a planner view from checked observations. The world journal sits beside them and can import the M1 file without writing to it.

The [editor implementation](../CLAUDE_VSCODE_PLAN.md) exercises the B08 dispatcher on one selected buffer. [Seven reviewed sources](VSCODE_REUSE.md) informed the integration. The preview stores only explicit user reminders and creates an editable, unsent draft.

## Who chooses the next step?

The owner supplies a goal, a success criterion and limits. The local core works backward from unmet conditions to skills that could satisfy them. It compares the resulting paths against observations, permissions and cost. The dispatcher binds the next approved step to a local implementation. A check of the actual outcome determines which facts can support the next decision. A model can propose a way to close a gap when the owner allows it. The default budget for asking a teacher is zero.

The planner should record which facts and revisions justified a step. A duplicate receipt or an unrelated observation should leave the route unchanged. A withdrawal stops affected work even if the earlier plan was valid. A missing fact may call for a measurement. A missing implementation or grant requires a different path or an explicit stop. Every retry spends budget. Only the owner can approve a different objective.

### Three views of one decision

| View | What it contains | What changes it |
|---|---|---|
| World and evidence | The owner's scoped facts, predictions, observations and unresolved objections | A new observation adds history. A contradiction can narrow the scope of a rule while preserving the old claim. |
| Capability graph | Approved local skill revisions with `requires`, `maintains` and `produces` relations, costs, local bindings and verifier references | Local review, an available implementation, a changed grant or a scoped counterexample can change which actions are eligible. |
| Execution graph | A plan for one goal revision with dependencies, expected effects, stop conditions and remaining budget | A changed dependency can invalidate an unexecuted branch. Discard stale plans and retain the decisions and observations needed for replay. |

For example, a catalogue preview needs a verified value. A checker needs a draft, a formatter needs the field role, and a schema reader can supply that role. If the checker rejects a change from `007` to `7`, a later decision can prefer a different formatter for identifiers while retaining numeric formatting for quantities.

## Runnable offline today

- [Design 3.0 rehearsal](../../applications/cli/v3.py) · follow the current flow above on invented receipts. From the repository root run `python -B applications/cli/v3.py check --execute --implementation none`.
- [Catalogue demo](../../scripts/orchestration_demo.py) · inspect how the [local planner](../../core/orchestration/README.md) chooses a route and remembers a scoped objection. From the repository root run `python -B scripts/orchestration_demo.py`.
- [Retry trial](../../core/world-model/trial.py) · predict and test the effect of delivering an event twice
- [Two-peer demonstration](../../research/experiments/skill-transfer/graph.py) · manual skill exchange and recording of a counterexample
- [Transfer experiment](../../research/experiments/skill-transfer/lab/README.md) · measure skill transfer under a fixed search budget

### Trace a decision in the prototype

1. Build an immutable [view](../../core/orchestration/model.py) of accepted facts, disputed facts, goals, grants, bindings and limits. The [local history](../../core/orchestration/evidence.py) supplies exclusions for the matching scope and verifier.
2. The [planner](../../core/orchestration/planning.py) walks backward from the goal, searches forward over eligible effects and reconstructs the dependencies of the proposed route. The search expansion limit and action budget are separate.
3. The [dispatcher](../../agents/orchestrator/dispatch.py) rejects a stale view, checks the route and calls one local worker and its checker. A checker error cannot establish that a skill failed on the merits.

The demonstration conservatively rejects a changed view. Reusing unaffected branches of a live plan is future work.

## 12 design blocks

The IDs and titles below are stable. The last column states each block's part in design 3.0. [V3.md](../V3.md#crosswalk-of-the-architecture-blocks) holds the full crosswalk. B13 to B20 stay deferred. No source names them, so no meaning is assigned ([T29](../TASKS.md)).

The 39 component contracts describe proposed interfaces and first acceptance tests. The [orchestration prototype](../../core/orchestration/README.md) demonstrates parts of B02, B04, B06, B08 and B10, and the design 3.0 rehearsal adds parts of B01, B03, B09 and B11. The planner searches a finite set of positive facts using predeclared skills and simulated local workers. Learning new skill contracts from traces remains a B07 research goal. The experiments do not provide process isolation, a live network or evidence of general intelligence. A local checker and a separate peer's independent replication are different levels of evidence.

| Block | Responsibility | Component contracts | Design 3.0 role and state |
|---|---|---|---|
| B01 · Graph kernel | Preserve typed history | [Kernel](../../core/graph-kernel/README.md), [graph records](../../protocols/graph/README.md) | World history. Versioned records in a [world journal](../../core/orchestration/world.py) are Implemented. Typed nodes and edges are Proposed. [§6](../DESIGN_3.md#6-a-correction-must-reach-the-right-decisions) |
| B02 · World model | Predict state changes and compare observations | [World model](../../core/world-model/README.md), [memory](../../core/memory/README.md), [desktop](../../applications/desktop/README.md) | World model and repair. Rebuilt projections are Implemented, targeted repair is Proposed. [§6](../DESIGN_3.md#6-a-correction-must-reach-the-right-decisions) |
| B03 · Knowledge acquisition | Capture authorized input | [Models](../../adapters/language-models/README.md), [developer tools](../../adapters/development-tools/README.md), [human feedback](../../adapters/human-feedback/README.md), [claims](../../protocols/knowledge/README.md) | Input to the reader, admitted as proposals. The boundary is Implemented, an ERGT reader for code is Unresolved. [§5](../DESIGN_3.md#5-how-the-graph-comes-into-existence) |
| B04 · Learning | Revise a decision within its observed scope | [Learning](../../core/learning/README.md), [experience records](../../protocols/experience/README.md) | Diagnose, then ask or test. A fixed local policy is Implemented, learning from outcomes is Proposed. [§9](../DESIGN_3.md#9-decide-which-question-is-worth-asking), [§10](../DESIGN_3.md#10-the-learning-loop-in-operation) |
| B05 · Causal intelligence | Compare interventions | [Causality](../../core/causality/README.md) | Change one reading or rule in a temporary view. Test cases exist, the mechanism is Proposed. [§9](../DESIGN_3.md#9-decide-which-question-is-worth-asking) |
| B06 · Reasoning and planning | Find unmet conditions and plan eligible steps | [Reasoning](../../core/reasoning/README.md), [planning](../../core/planning/README.md), [explorer](../../applications/graph-explorer/README.md) | Choose one action on a route whose conditions hold together. Implemented for finite facts. [§8](../DESIGN_3.md#8-the-graph-directs-the-agents) |
| B07 · Skill synthesis | Compose skills with verifiable effects | [Synthesis](../../core/skill-synthesis/README.md), [skill records](../../protocols/skill/README.md) | Induce a guarded rule and try to refute it. Proposed. [§7](../DESIGN_3.md#7-how-experience-becomes-a-skill) |
| B08 · Agent runtime | Dispatch and cancel authorized steps | [Orchestrator](../../agents/orchestrator/README.md), [runtime](../../agents/runtime/README.md), [tools](../../agents/tools/README.md), [coding assistant](../../applications/coding-assistant/README.md) | Independent supervisor that rechecks permission before one step. Implemented for trusted local workers, without isolation. [§8](../DESIGN_3.md#8-the-graph-directs-the-agents) |
| B09 · Distributed graph | Exchange selected records | [Transport](../../network/p2p/README.md), [discovery](../../network/discovery/README.md), [sync](../../network/synchronization/README.md), [replication](../../network/replication/README.md), [compute](../../network/distributed-compute/README.md), [bootstrap](../../infrastructure/bootstrap/README.md), [deployment](../../infrastructure/deployment/README.md) | Owner-approved exchange. A local data-only seam is Implemented, transport and signatures are Proposed. [§11](../DESIGN_3.md#11-a-global-graph-without-a-central-owner) |
| B10 · Verification and trust | Check claims and objections | [Knowledge](../../core/knowledge/README.md), [evidence](../../protocols/evidence/README.md), [trust](../../network/trust/README.md) | Independent evidence, dispute and withdrawal. Implemented in a local journal, reproduction by others is Proposed. [§6](../DESIGN_3.md#6-a-correction-must-reach-the-right-decisions), [§11](../DESIGN_3.md#11-a-global-graph-without-a-central-owner) |
| B11 · Privacy and ownership | Enforce owner choices | [Consent](../../privacy/consent/README.md), [release boundaries](../../privacy/data-boundaries/README.md), [access](../../privacy/access-control/README.md), [vault](../../privacy/local-vault/README.md), [delegation](../../agents/permissions/README.md) | Exact preview and approval bound to bytes and destination. Implemented. Vault and access policy are Proposed. [§11](../DESIGN_3.md#11-a-global-graph-without-a-central-owner) |
| B12 · Evaluation | Measure effects and total cost | [Test runners](../../adapters/test-runners/README.md), [observability](../../infrastructure/observability/README.md), [CLI](../../applications/cli/README.md) | Transfer study and expansion criteria. The protocol is frozen, no data exists. [§14](../DESIGN_3.md#14-the-decisive-transfer-study), [§15](../DESIGN_3.md#15-how-expansion-decisions-are-made) |

## Public graph views

These are questions a participant can ask of approved records shared across nodes. A receiver builds its own local capability and execution views. No node has to hold the whole graph. Private episodes, local trust preferences and access decisions stay on the device.

| View | Question |
|---|---|
| Concept | Which terms share a meaning here? |
| Knowledge | Where does a claim hold? |
| Causal | Which comparison isolated the effect? |
| Skill | Which operations can compose? |
| Experience | What changed in a published trial? |
| Failure | Which case breaks the rule? |
| Evidence | Who reproduced this result independently? |
| Planning | Which paths can reach the goal? |
| Provenance | Which source and terms apply? |
| Trust | Which reports share one source? |

## Technology candidates

Each row names a hypothesis to benchmark before adoption. These choices create no installation requirements for the examples.

| Candidates | Test before adoption |
|---|---|
| Rust, Python, SQLite, DuckDB | Compare replay accuracy, latency and memory on one laptop. |
| gRPC, Protobuf, libp2p, CRDTs | Reconnect three peers after conflicting updates and retain both objections. |
| WebAssembly, Tree-sitter, llama.cpp | Measure isolated execution, parse coverage and optional local model cost separately. |
| TypeScript, React | Test offline graph inspection in both writing directions. |
| OpenTelemetry, OCI containers | Verify local-only metrics and restoration with networking disabled. |

## What would establish the value of the graph?

Hold the goal, evidence, permissions and budget fixed. Give a flat matcher and a linked planner the same skill descriptions. Change one dependency at a time and trace the selected path. Add an unrelated claim as a control. Compare both with the same prior objections and with updates disabled. Count planning, verification and failed attempts. A change in path demonstrates responsiveness. A measured gain requires fresh cases, uncertainty estimates and a comparison with the best simpler policy. See [strategy](../STRATEGY.md).

## Proposed build order

These are capability milestones by block. Use the [orchestration plan](../ORCHESTRATION_PLAN.md) for current implementation order and acceptance checks, and [section 16](../DESIGN_3.md#16-the-first-90-days) for the proposed research sequence, which starts with a data audit.

1. **Local baseline.** Start with B01, B02, B11 and B12. Reproduce one prediction offline and verify that no private input leaves the device.
2. **Learning and review.** Add B03–B05, B07 and B10. Transfer a skill manually and retain a counterexample from a second project.
3. **Controlled action.** Extend the B06 and B08 demonstration to isolated execution. Complete a fresh task under explicit permissions and stop an unauthorized step.
4. **Independent peers.** Add B09. Test offline operation during an outage and compare performance against personal knowledge alone.
