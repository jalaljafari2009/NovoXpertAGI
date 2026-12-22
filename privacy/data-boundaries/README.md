# Data release boundaries

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Construct the smallest permitted exchange record from private local evidence.

| Contract | Requirement |
|---|---|
| Input | A candidate projection, destination policy, allowed field schema, rights information and the owner's release decision. |
| Output | The exact reviewed public bytes or a list of blocking field categories without private values. |
| Boundary | Reject unexpected fields, embedded identifiers, local grants, private plan traces and unreviewed changes. Even an allowed operation sequence may expose a sensitive method. |

## First acceptance test

Add a synthetic private path inside an otherwise valid evidence payload. Reject release and confirm that neither the outgoing buffer nor the rejection message contains the path.

See also [consent](../../privacy/consent/README.md) and [experience records](../../protocols/experience/README.md).
