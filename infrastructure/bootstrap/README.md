# Independent bootstrap

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Initialize an offline node from local configuration and optionally connect it to sources chosen by the operator.

| Contract | Requirement |
|---|---|
| Input | A local profile, trusted initial snapshot if available, accepted schema revisions and optional peer addresses. |
| Output | An initialized local store and a readiness report that distinguishes local planning, available skill and verifier bindings, and peer connectivity. Restore historical plans for inspection only. |
| Boundary | Allow an empty peer list. Never substitute an unapproved default directory when an operator's selected source fails. |

## First acceptance test

Initialize from a local snapshot with all configured peer addresses unreachable. Query a known record and check that the node reports local readiness, failed connectivity and no attempts to contact unlisted sources.

See also [discovery](../../network/discovery/README.md) and [selective replication](../../network/replication/README.md).
