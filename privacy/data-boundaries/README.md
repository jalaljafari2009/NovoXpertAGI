# Data release boundaries

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Construct the smallest permitted exchange record from private local evidence.

| Contract | Requirement |
|---|---|
| Input | A candidate projection, destination policy, allowed field schema, rights information and the owner's release decision. |
| Output | The exact reviewed public bytes or a list of blocking field categories without private values. |
| Boundary | Reject unexpected fields, embedded identifiers, local grants, private plan traces and unreviewed changes. Even an allowed operation sequence may expose a sensitive method. |

**In [Design 3.0, section 11](../../docs/DESIGN_3.md#11-a-global-graph-without-a-central-owner),** a shared lesson has a closed set of declared fields. [exchange.py](../../core/orchestration/exchange.py) refuses any extra field ([tests](../../tests/privacy/test_exchange_privacy.py)). It does not yet inspect the free text of `evidence` or limit its size, so the owner's review of the preview is the only guard there.

## First acceptance test

Add a synthetic private path inside an otherwise valid evidence payload. Reject release and confirm that neither the outgoing buffer nor the rejection message contains the path.

See also [consent](../../privacy/consent/README.md) and [experience records](../../protocols/experience/README.md).
