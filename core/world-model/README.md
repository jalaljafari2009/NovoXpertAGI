# Local world model

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Predict what an action will change, then compare that prediction with what actually happened.

| Contract | Requirement |
|---|---|
| Input | A local state revision, action, preconditions, expected outcome and subsequent observation tied to the run. |
| Output | A predicted state change, observed change and a discrepancy record when they disagree. |
| Boundary | Keep predictions separate from observations. A failed prediction must remain visible when a model is revised. |

## First acceptance test

Simulate retrying an event. Compare appending every delivery with inserting once under a unique event ID. Then reuse one ID for two distinct events. A rule that suppresses the second event must lose its claim to work for that case.

The [local trial](trial.py) uses a small SQL example to illustrate the retry problem and the reused-ID counterexample. The broader state and prediction interface above is a design target.

See also [causal comparisons](../../core/causality/README.md) and [planning](../../core/planning/README.md).
