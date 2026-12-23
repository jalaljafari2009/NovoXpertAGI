# Local world model

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Predict what an action will change, then compare that prediction with what actually happened.

| Contract | Requirement |
|---|---|
| Input | A local state revision, action, preconditions, expected outcome and subsequent observation tied to the run. |
| Output | A predicted state change, observed change and a discrepancy record when they disagree. |
| Boundary | Keep predictions separate from observations. A failed prediction must remain visible when a model is revised. |

## Which facts can support a plan?

The proposed world and evidence view records what was observed, disputed or left unknown at a given revision. A predicted transition belongs to the candidate plan. Enter it as an observation only after checking the actual outcome. Retain the failed prediction and the observation together.

In the [catalogue demonstration](../../research/experiments/orchestration/catalogue.py), the field role changes the interpretation of leading zeros. The checker can reject a draft even when the formatting operation completed normally.

**In [Design 3.0, section 6](../../docs/DESIGN_3.md#6-a-correction-must-reach-the-right-decisions),** this component also carries corrections and withdrawals to the decisions that used them. [world.py](../../core/orchestration/world.py) implements the versioned record, withdrawal and full rebuild. Rebuilding only the affected dependents is proposed.

## First acceptance test

Simulate retrying an event. Compare appending every delivery with inserting once under a unique event ID. Then reuse one ID for two distinct events. A rule that suppresses the second event must lose its claim to work for that case.

The [local trial](trial.py) uses a small SQL example to illustrate the retry problem and the reused-ID counterexample. The broader state and prediction interface above is a design target.

See also [causal comparisons](../../core/causality/README.md) and [planning](../../core/planning/README.md).
