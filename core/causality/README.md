# Causal comparisons

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Evaluate a proposed effect by comparing runs that differ in a specified intervention.

| Contract | Requirement |
|---|---|
| Input | A baseline, intervention, outcome measure, environment fingerprint, controlled conditions and repeated trial observations. |
| Output | A scoped effect estimate with supporting trial IDs, variation and unresolved confounders, or an inconclusive decision. |
| Boundary | Flag missing controls and changes in unrelated conditions. Restrict the conclusion to the conditions tested. |

## First acceptance test

Replay a fixed stream under two insertion strategies. Repeat after changing the input stream for only one strategy. The second pair must be marked incomparable until the same stream is restored.

See also [world model](../../core/world-model/README.md) and [evidence records](../../protocols/evidence/README.md).
