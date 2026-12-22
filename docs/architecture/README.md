# NovoXpertAGI architecture

[Technical paper](../../research/papers/architecture.md) · [Shared skills blueprint](../blueprints/shared-skills.md) · [Orchestration plan](../ORCHESTRATION_PLAN.md) · [Source map](SOURCE_MAP.md) · [Worktrees](../worktrees.md)

A personal node predicts what an action will change, chooses an authorized way to test it and keeps the evidence. With permission, it can share a scoped claim for another node to reproduce. Each recipient decides which records to retain and which evidence to trust. A global graph would emerge from these overlapping collections.

The [editor implementation](../CLAUDE_VSCODE_PLAN.md) exercises the B08 dispatcher on one selected buffer. [Seven reviewed sources](VSCODE_REUSE.md) informed the integration. The preview stores only explicit user reminders and creates an editable, unsent draft.

## Who chooses the next step?

The owner supplies a goal, a success criterion and limits. The local core works backward from unmet conditions to skills that could satisfy them. It compares the resulting paths against observations, permissions and cost. The dispatcher binds the next approved step to a local implementation. A check of the actual outcome determines which facts can support the next decision. A model can propose a way to close a gap when the owner allows it.

### Three views of one decision

| View | What it contains | What changes it |
|---|---|---|
| World and evidence | The owner's scoped facts, predictions, observations and unresolved objections | A new observation adds history. A contradiction can narrow the scope of a rule while preserving the old claim. |
| Capability graph | Approved local skill revisions with `requires`, `maintains` and `produces` relations, costs, local bindings and verifier references | Local review, an available implementation, a changed grant or a scoped counterexample can change which actions are eligible. |
| Execution graph | A plan for one goal revision with dependencies, expected effects, stop conditions and remaining budget | A changed dependency can invalidate an unexecuted branch. Discard stale plans and retain the decisions and observations needed for replay. |

For example, a catalogue preview needs a verified value. A checker needs a draft, a formatter needs the field role, and a schema reader can supply that role. If the checker rejects a change from `007` to `7`, a later decision can prefer a different formatter for identifiers while retaining numeric formatting for quantities.

### Proposed decision loop

```mermaid
flowchart TD
    G["Owner goal and limits"] --> N["Find unmet conditions"]
    W["World and evidence"] --> N
    N --> P["Compare candidate plans"]
    C["Local capability graph"] --> P
    P -->|No eligible path| H["Explain gap or ask owner"]
    P -->|Eligible path| D["Recheck grant and dispatch one step"]
    D --> V["Verify observed effects"]
    V --> W
    V -->|Goal confirmed| T["Return checked result"]
    V -->|Relevant discrepancy| R["Invalidate affected steps"]
    R --> N
```

In the target design the planner records which facts and revisions justified a step. A duplicate receipt or an unrelated observation should leave the route unchanged. A withdrawal stops affected work even if the earlier plan was valid. A missing fact may call for a measurement. A missing implementation or grant requires a different path or an explicit stop. Every retry spends budget. Only the owner can approve a different objective.

## Runnable offline today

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

The 39 component contracts describe proposed interfaces and first acceptance tests. The [orchestration prototype](../../core/orchestration/README.md) demonstrates parts of B02, B04, B06, B08 and B10. It searches a finite set of positive facts using predeclared skills and simulated local workers. Learning new skill contracts from traces remains a B07 research goal. The experiments do not provide process isolation, a live network or evidence of general intelligence. A local checker and a separate peer's independent replication are different levels of evidence.

| Block | Responsibility | Component contracts |
|---|---|---|
| B01 · Graph kernel | Preserve typed history | [Kernel](../../core/graph-kernel/README.md), [graph records](../../protocols/graph/README.md) |
| B02 · World model | Predict state changes and compare observations | [World model](../../core/world-model/README.md), [memory](../../core/memory/README.md), [desktop](../../applications/desktop/README.md) |
| B03 · Knowledge acquisition | Capture authorized input | [Models](../../adapters/language-models/README.md), [developer tools](../../adapters/development-tools/README.md), [human feedback](../../adapters/human-feedback/README.md), [claims](../../protocols/knowledge/README.md) |
| B04 · Learning | Revise a decision within its observed scope | [Learning](../../core/learning/README.md), [experience records](../../protocols/experience/README.md) |
| B05 · Causal intelligence | Compare interventions | [Causality](../../core/causality/README.md) |
| B06 · Reasoning and planning | Find unmet conditions and plan eligible steps | [Reasoning](../../core/reasoning/README.md), [planning](../../core/planning/README.md), [explorer](../../applications/graph-explorer/README.md) |
| B07 · Skill synthesis | Compose skills with verifiable effects | [Synthesis](../../core/skill-synthesis/README.md), [skill records](../../protocols/skill/README.md) |
| B08 · Agent runtime | Dispatch and cancel authorized steps | [Orchestrator](../../agents/orchestrator/README.md), [runtime](../../agents/runtime/README.md), [tools](../../agents/tools/README.md), [coding assistant](../../applications/coding-assistant/README.md) |
| B09 · Distributed graph | Exchange selected records | [Transport](../../network/p2p/README.md), [discovery](../../network/discovery/README.md), [sync](../../network/synchronization/README.md), [replication](../../network/replication/README.md), [compute](../../network/distributed-compute/README.md), [bootstrap](../../infrastructure/bootstrap/README.md), [deployment](../../infrastructure/deployment/README.md) |
| B10 · Verification and trust | Check claims and objections | [Knowledge](../../core/knowledge/README.md), [evidence](../../protocols/evidence/README.md), [trust](../../network/trust/README.md) |
| B11 · Privacy and ownership | Enforce owner choices | [Consent](../../privacy/consent/README.md), [release boundaries](../../privacy/data-boundaries/README.md), [access](../../privacy/access-control/README.md), [vault](../../privacy/local-vault/README.md), [delegation](../../agents/permissions/README.md) |
| B12 · Evaluation | Measure effects and total cost | [Test runners](../../adapters/test-runners/README.md), [observability](../../infrastructure/observability/README.md), [CLI](../../applications/cli/README.md) |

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

These are capability milestones. Use the [orchestration plan](../ORCHESTRATION_PLAN.md) for current implementation order and acceptance checks.

1. **Local baseline.** Start with B01, B02, B11 and B12. Reproduce one prediction offline and verify that no private input leaves the device.
2. **Learning and review.** Add B03–B05, B07 and B10. Transfer a skill manually and retain a counterexample from a second project.
3. **Controlled action.** Extend the B06 and B08 demonstration to isolated execution. Complete a fresh task under explicit permissions and stop an unauthorized step.
4. **Independent peers.** Add B09. Test offline operation during an outage and compare performance against personal knowledge alone.
