# Selective replication

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Keep selected public collections usable through outages without requiring every participant to store the whole graph.

| Contract | Requirement |
|---|---|
| Input | A collection manifest, selected revisions, storage ceiling, retention policy and dependency references. |
| Output | A local snapshot with a list of available dependencies, missing records and versions flagged for review. |
| Boundary | Never silently evict pinned records. A withdrawn dependency puts affected recipes under review. Prior public copies may survive. |

## First acceptance test

Pin a recipe and two dependencies, then simulate a publisher outage. Read all three offline. Apply a withdrawal notice for one dependency and verify that the recipe loses its ready state. An unrelated recipe with independent dependencies must remain usable.

See also [synchronization](../../network/synchronization/README.md) and [trust assessment](../../network/trust/README.md).
