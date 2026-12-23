# Graph kernel

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Preserve the history of a changing graph while allowing a reader to inspect any earlier state.

| Contract | Requirement |
|---|---|
| Input | A batch of node and edge records, their IDs, the expected base revision and an operation ID. |
| Output | A committed revision and the IDs added, or a conflict with the current revision. |
| Boundary | Apply a batch atomically. Refuse dangling edges and reject reuse of an operation ID for different content. |

## Preserve evidence when a plan expires

Index the revisions used by each local plan. A changed fact or skill should identify the dependent steps that need review. Replaying an identical batch should trigger no replanning. Discarding a temporary execution graph leaves the observations, objections and decision references available for audit.

The synchronization layer can hold incomplete records outside the committed graph until all required endpoints arrive.

**In [Design 3.0, section 6](../../docs/DESIGN_3.md#6-a-correction-must-reach-the-right-decisions),** the typed history is a versioned journal and every graph is rebuilt from it. [world.py](../../core/orchestration/world.py) implements idempotent records with conflicts and withdrawal floors. It has no edges and no expected base revision, so the atomic node and edge batch above remains proposed.

## First acceptance test

Commit two nodes and one edge. Replay the same batch and verify that the revision and counts stay unchanged. Submit a batch with a missing endpoint and verify that none of its nodes appear.

See also [graph records](../../protocols/graph/README.md) and [world model](../../core/world-model/README.md).
