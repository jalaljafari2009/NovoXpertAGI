# Deployment and recovery

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Package a reproducible local node or independent mirror that can be upgraded and restored by its operator.

| Contract | Requirement |
|---|---|
| Input | A pinned release manifest, operator-selected role, storage paths, resource limits and a pre-upgrade snapshot. |
| Output | A running instance with a local health report or a recoverable startup failure with the prior data intact. |
| Boundary | A local profile exposes no service to the network by default. Prevent destructive migrations without a validated recovery path. |

## First acceptance test

Start a local node from a snapshot with networking disabled. Simulate an interrupted upgrade, restore the previous revision and verify that all pinned records remain readable. Remove a local verifier binding before recovery and confirm that an earlier plan cannot silently resume.

See also [bootstrap](../../infrastructure/bootstrap/README.md) and [observability](../../infrastructure/observability/README.md).
