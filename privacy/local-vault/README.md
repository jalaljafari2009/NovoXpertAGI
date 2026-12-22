# Private local storage

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Keep sensitive material under the owner's control while letting the graph refer to it indirectly.

| Contract | Requirement |
|---|---|
| Input | A private object, owner-defined namespace, retention rules and an authorized read, write or removal request. |
| Output | A local opaque reference, authorized contents or an unavailable status. |
| Boundary | Exclude private references and values from public projections. A removed value must never silently resolve to a later object. Any pending step that needs the removed value must request fresh input or stop. |

## First acceptance test

Store a synthetic secret, link an episode to it and remove the object. Check that private retrieval reports it unavailable, the episode remains interpretable and no public projection contains the secret or its local reference.

See also [access control](../../privacy/access-control/README.md) and [local memory](../../core/memory/README.md).
