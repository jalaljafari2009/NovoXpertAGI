# Graph kernel

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Preserve the history of a changing graph while allowing a reader to inspect any earlier state.

| Contract | Requirement |
|---|---|
| Input | A batch of node and edge records, their IDs, the expected base revision and an operation ID. |
| Output | A committed revision and the IDs added, or a conflict with the current revision. |
| Boundary | Apply a batch atomically. Refuse dangling edges and reject reuse of an operation ID for different content. |

## First acceptance test

Commit two nodes and one edge. Replay the same batch and verify that the revision and counts stay unchanged. Submit a batch with a missing endpoint and verify that none of its nodes appear.

See also [graph records](../../protocols/graph/README.md) and [world model](../../core/world-model/README.md).
