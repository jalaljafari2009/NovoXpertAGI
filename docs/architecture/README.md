# NovoXpertAGI architecture

[Technical paper](../../research/papers/architecture.md) · [Shared skills blueprint](../blueprints/shared-skills.md) · [Worktrees](../worktrees.md)

A personal node predicts what an action will change, chooses an authorized way to test it and keeps the evidence. With permission, it can share a scoped claim for another node to reproduce. Each recipient decides which records to retain and which evidence to trust. A global graph would emerge from these overlapping collections.

**Runnable offline today**

- [Retry trial](../../core/world-model/trial.py) · predict and test the effect of delivering an event twice
- [Two-peer demonstration](../../research/experiments/skill-transfer/graph.py) · manual skill exchange and recording of a counterexample
- [Transfer experiment](../../research/experiments/skill-transfer/lab/README.md) · measure skill transfer under a fixed search budget

## 12 design blocks

The 39 linked contracts describe proposed interfaces and first acceptance tests. The three experiments above cover only parts of this design.

| Block | Responsibility | Component contracts |
|---|---|---|
| B01 · Graph kernel | Preserve typed history | [Kernel](../../core/graph-kernel/README.md), [graph records](../../protocols/graph/README.md) |
| B02 · World model | Predict state changes | [World model](../../core/world-model/README.md), [memory](../../core/memory/README.md), [desktop](../../applications/desktop/README.md) |
| B03 · Knowledge acquisition | Capture authorized input | [Models](../../adapters/language-models/README.md), [developer tools](../../adapters/development-tools/README.md), [human feedback](../../adapters/human-feedback/README.md), [claims](../../protocols/knowledge/README.md) |
| B04 · Learning | Generalize from episodes | [Learning](../../core/learning/README.md), [experience records](../../protocols/experience/README.md) |
| B05 · Causal intelligence | Compare interventions | [Causality](../../core/causality/README.md) |
| B06 · Reasoning and planning | Inspect possible paths | [Reasoning](../../core/reasoning/README.md), [planning](../../core/planning/README.md), [explorer](../../applications/graph-explorer/README.md) |
| B07 · Skill synthesis | Compose bounded operations | [Synthesis](../../core/skill-synthesis/README.md), [skill records](../../protocols/skill/README.md) |
| B08 · Agent runtime | Delegate permitted actions | [Orchestrator](../../agents/orchestrator/README.md), [runtime](../../agents/runtime/README.md), [tools](../../agents/tools/README.md), [coding assistant](../../applications/coding-assistant/README.md) |
| B09 · Distributed graph | Exchange selected records | [Transport](../../network/p2p/README.md), [discovery](../../network/discovery/README.md), [sync](../../network/synchronization/README.md), [replication](../../network/replication/README.md), [compute](../../network/distributed-compute/README.md), [bootstrap](../../infrastructure/bootstrap/README.md), [deployment](../../infrastructure/deployment/README.md) |
| B10 · Verification and trust | Check claims and objections | [Knowledge](../../core/knowledge/README.md), [evidence](../../protocols/evidence/README.md), [trust](../../network/trust/README.md) |
| B11 · Privacy and ownership | Enforce owner choices | [Consent](../../privacy/consent/README.md), [release boundaries](../../privacy/data-boundaries/README.md), [access](../../privacy/access-control/README.md), [vault](../../privacy/local-vault/README.md), [delegation](../../agents/permissions/README.md) |
| B12 · Evaluation | Measure effects and total cost | [Test runners](../../adapters/test-runners/README.md), [observability](../../infrastructure/observability/README.md), [CLI](../../applications/cli/README.md) |

## Public graph views

These are queries over permitted records. No node has to hold the whole graph. Private episodes, local trust preferences and access decisions stay on the device.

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

## Proposed build order

1. **Local baseline.** Start with B01, B02, B11 and B12. Reproduce one prediction offline and verify that no private input leaves the device.
2. **Learning and review.** Add B03–B05, B07 and B10. Transfer a skill manually and retain a counterexample from a second project.
3. **Controlled action.** Add B06 and B08. Complete a fresh task under explicit permissions and stop an unauthorized step.
4. **Independent peers.** Add B09. Test offline operation during an outage and compare performance against personal knowledge alone.
