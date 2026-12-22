# Graph synchronization

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Reconcile overlapping collections of immutable public records while retaining evidence of disagreement.

| Contract | Requirement |
|---|---|
| Input | A local record inventory, remote inventory, subscription scope, transfer budget and withdrawal records. |
| Output | A bounded set of missing records to request, unresolved dependencies and conflicts requiring review. |
| Boundary | Never replace one claim with another solely because its timestamp is later. Keep authorization and source preferences local. |

## First acceptance test

Give peers opposing claims about the same operation. Exchange records in opposite orders and replay one twice. Both peers should end with the same distinct records and still be free to rank them differently. The duplicate delivery must trigger neither a new verification job nor a new plan revision.

See also [graph records](../../protocols/graph/README.md) and [replication](../../network/replication/README.md).
