# Local access control

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Decide whether a particular actor may perform one operation on a resource at the moment of use.

| Contract | Requirement |
|---|---|
| Input | Actor, action, resource identity, project scope, current grants and the owner's policy revision. |
| Output | An allow or deny decision with a policy reference and a minimal local audit entry. |
| Boundary | Recheck the effective grant before dispatch even when the plan has already passed review. Deny missing, expired and ambiguous grants. Permission to read never implies permission to publish or invoke a remote service. |

## First acceptance test

Allow an agent to read project A, then request a resource in B through an alias. Resolve the actual resource before checking access and deny the cross-project read.

See also [agent permissions](../../agents/permissions/README.md) and [private storage](../../privacy/local-vault/README.md).
