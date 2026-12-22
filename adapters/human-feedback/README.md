# Human feedback adapter

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Capture an expert's correction in the language and context in which the distinction matters.

| Contract | Requirement |
|---|---|
| Input | A claim reference, local context, expected behavior, optional invented example and the contributor's attribution preferences. |
| Output | A local correction linked to the contested claim, the conditions under which it applies and an optional proposed test for review. |
| Boundary | Separate consent to retain feedback from permission to publish it. A correction must not rewrite the original observation. |

## First acceptance test

Record a correction explaining that an identifier has significant leading zeros. Generate a proposed input and expected output while leaving the original result accessible. Decline publication and verify that nothing is queued.

See also [knowledge assessment](../../core/knowledge/README.md) and [consent](../../privacy/consent/README.md).
