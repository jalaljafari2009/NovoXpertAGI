# Consent decisions

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Give the owner separate control over knowledge sharing, remote model use and donated computation.

| Contract | Requirement |
|---|---|
| Input | An owner decision, purpose, exact reviewed content or job, destination, duration and resource scope. |
| Output | A local, revocable authorization bound to that decision, or a refusal with no side effect. |
| Boundary | Default all three purposes to off. Reconfirm a changed destination or payload. Revocation cannot recall existing public copies. |

## First acceptance test

Approve one synthetic packet for a team mirror. Generate a revised plan that attempts to send the same packet to a public mirror and start a compute job. Both must be rejected while the original team decision stays intact.

See also [data boundaries](../../privacy/data-boundaries/README.md) and [voluntary computation](../../network/distributed-compute/README.md).
