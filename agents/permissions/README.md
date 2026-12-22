# Agent permissions

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Limit what a worker can do on a user's behalf for a specific task.

| Contract | Requirement |
|---|---|
| Input | The parent grant, worker identity, requested actions, resources, limits and expiry. |
| Output | A short-lived grant restricted to the intersection of permitted scopes, or a denial with the missing right. |
| Boundary | A child task cannot increase scope, extend expiry or revive a revoked parent grant. A replacement plan must resolve grants again before resuming work. |

## First acceptance test

Give a worker read access to one file and let it request write access for a child. Deny the write. Revoke the parent and confirm that the child's previously permitted read also stops.

See also [access control](../../privacy/access-control/README.md) and [orchestration](../../agents/orchestrator/README.md).
