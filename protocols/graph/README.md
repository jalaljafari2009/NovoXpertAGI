# Graph records

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Define a portable representation of immutable nodes, relationships and revisions for independently implemented readers.

| Contract | Requirement |
|---|---|
| Input | A schema identifier, record ID, kind, revision, scope, payload and typed references to related records. |
| Output | A validated node or edge with preserved identity and provenance, or an explicit compatibility error. |
| Boundary | Keep unresolved dependencies pending. Reject conflicting content under one identity and unsupported required fields. |

## Scope of a graph revision

Keep evidence revisions addressable across changes to local bindings and authority. The receiver reconstructs its capability view from approved contracts. Execution edges belong to a particular goal and plan revision. Local task graphs and grants stay private when sharing evidence. Replaying a trace can explain a previous choice without reviving its permissions.

## First acceptance test

Deliver a `supersedes` edge before either endpoint. Keep it pending until both revisions arrive. Round-trip the resulting graph and verify that the earlier revision remains addressable.

See also [graph kernel](../../core/graph-kernel/README.md) and [synchronization](../../network/synchronization/README.md).
