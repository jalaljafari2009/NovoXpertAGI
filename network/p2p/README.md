# Peer transport

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Exchange bounded public records between independently operated peers over explicitly enabled connections.

| Contract | Requirement |
|---|---|
| Input | A selected peer, negotiated capabilities, approved record IDs and byte limits. |
| Output | A transfer receipt listing accepted, rejected and incomplete records for local validation. |
| Boundary | Keep private state, worker bindings, execution plans and grants local. Do not start a connection in offline mode. Receiving a record grants no execution authority. |

## First acceptance test

Connect two local test peers. Interrupt a transfer halfway through a record and check that the partial record remains unusable. Reconnect, finish the transfer and verify that the receiver validates it once.

See also [discovery](../../network/discovery/README.md) and [synchronization](../../network/synchronization/README.md).
