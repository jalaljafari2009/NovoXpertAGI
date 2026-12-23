# Consent decisions

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Give the owner separate control over knowledge sharing, remote model use and donated computation.

| Contract | Requirement |
|---|---|
| Input | An owner decision, purpose, exact reviewed content or job, destination, duration and resource scope. |
| Output | A local, revocable authorization bound to that decision, or a refusal with no side effect. |
| Boundary | Default all three purposes to off. Reconfirm a changed destination or payload. Revocation cannot recall existing public copies. |

**In [Design 3.0, section 11](../../docs/DESIGN_3.md#11-a-global-graph-without-a-central-owner),** an export approval covers the exact bytes and one destination, and changing either voids it. This is implemented for handoffs and lessons ([tests](../../tests/privacy/test_export_approval.py)). Duration, revocation and the other two purposes are proposed.

## First acceptance test

Approve one synthetic packet for a team mirror. Generate a revised plan that attempts to send the same packet to a public mirror and start a compute job. Both must be rejected while the original team decision stays intact.

See also [data boundaries](../../privacy/data-boundaries/README.md) and [voluntary computation](../../network/distributed-compute/README.md).
