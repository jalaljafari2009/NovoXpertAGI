# Experience records

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Relate an action to the local circumstances and observations needed to learn from it.

| Contract | Requirement |
|---|---|
| Input | Local run ID, project revision, prior state reference, goal and plan revisions, selected skill and verifier versions, action, prediction, observed outcome and environment description. |
| Output | A local episode linking the action and its prediction to the observed state, including incomplete or cancelled runs. |
| Boundary | Keep raw episodes local by default. Any shared derivative must pass a separate release check and carry its own provenance. |

## First acceptance test

Interrupt an action before its final observation. Replay the episode and verify that the missing result stays unknown. It must not count as a success or a reproducible counterexample.

See also [local memory](../../core/memory/README.md) and [data boundaries](../../privacy/data-boundaries/README.md).
