# Peer and collection discovery

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Find independent sources for a user-selected public collection without requiring a universal directory.

| Contract | Requirement |
|---|---|
| Input | User-approved directories or peers, a public collection ID, allowed transports and freshness limits. |
| Output | A set of candidate endpoints with source, advertised capabilities and expiry. A remote advertisement remains a claim until the receiver identifies a locally permitted binding. |
| Boundary | Send only public lookup fields. Discovery does not imply trust. Respect disabled sources and offline mode. |

## First acceptance test

Configure two test directories and make one unavailable. Resolve a public collection through the second. Inspect the lookup and confirm that no private task name or project path was transmitted.

See also [bootstrap](../../infrastructure/bootstrap/README.md) and [peer transport](../../network/p2p/README.md).
