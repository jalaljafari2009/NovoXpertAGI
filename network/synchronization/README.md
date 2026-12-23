# Graph synchronization

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Reconcile overlapping collections of immutable public records while retaining evidence of disagreement.

| Contract | Requirement |
|---|---|
| Input | A local record inventory, remote inventory, subscription scope, transfer budget and withdrawal records. |
| Output | A bounded set of missing records to request, unresolved dependencies and conflicts requiring review. |
| Boundary | Never replace one claim with another solely because its timestamp is later. Keep authorization and source preferences local. |

**In [Design 3.0, section 11](../../docs/DESIGN_3.md#11-a-global-graph-without-a-central-owner),** a node that returns with older state must not revive a withdrawn lesson. [exchange.py](../../core/orchestration/exchange.py) implements this with a stored withdrawal floor, including a withdrawal that arrives before its lesson ([tests](../../tests/integration/test_exchange.py)). Reconciling inventories between peers is proposed.

## First acceptance test

Give peers opposing claims about the same operation. Exchange records in opposite orders and replay one twice. Both peers should end with the same distinct records and still be free to rank them differently. The duplicate delivery must trigger neither a new verification job nor a new plan revision.

See also [graph records](../../protocols/graph/README.md) and [replication](../../network/replication/README.md).
