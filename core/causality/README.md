# Causal comparisons

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Evaluate a proposed effect by comparing runs that differ in a specified intervention.

| Contract | Requirement |
|---|---|
| Input | A baseline, intervention, outcome measure, environment fingerprint, controlled conditions and repeated trial observations. |
| Output | A scoped effect estimate with supporting trial IDs, variation and unresolved confounders, or an inconclusive decision. |
| Boundary | Flag missing controls and changes in unrelated conditions. Restrict the conclusion to the conditions tested. |

## Isolate the change in a decision

Run the same schedule with and without a scoped objection to estimate the effect of memory. To measure the separate value of graph links, give both the flat matcher and the linked planner the same objections and skill descriptions. Charge both for planning and verification. Keep a trace of eligible choices and the one dispatched in each arm.

**In [Design 3.0, section 9](../../docs/DESIGN_3.md#9-decide-which-question-is-worth-asking),** a suspected cause is tested by substituting one reading or one rule in a temporary view. [test_causality.py](../../tests/integration/test_causality.py) shows the comparison on invented receipts. A reusable temporary view is proposed.

## First acceptance test

Replay a fixed stream under two insertion strategies. Repeat after changing the input stream for only one strategy. The second pair must be marked incomparable until the same stream is restored.

See also [world model](../../core/world-model/README.md) and [evidence records](../../protocols/evidence/README.md).
