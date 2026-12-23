# Knowledge and disagreement

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Organize claims by meaning and scope so contradictory observations can coexist.

| Contract | Requirement |
|---|---|
| Input | A claim, its scope and provenance, links to supporting or opposing evidence and a local review policy. |
| Output | A scoped assessment with its evidence references, unresolved objections and context restrictions. |
| Boundary | Treat an imported assertion as a proposal. Preserve minority and contradictory evidence through updates. |

## Eligibility for planning

A claim can remain searchable without satisfying a prerequisite. When two supported interpretations disagree in the current scope, expose a disputed condition to the planner. A verifier can resolve the local decision while leaving the original disagreement visible.

**In [Design 3.0, section 6](../../docs/DESIGN_3.md#6-a-correction-must-reach-the-right-decisions),** a dispute suspends automatic use and keeps both sides. [world.py](../../core/orchestration/world.py) marks a record `disputed` when different content arrives under the same key. Detecting that two separate claims contradict each other is proposed.

## First acceptance test

Record that spaces can be removed from one catalogue's IDs and that spaces separate two fields in another. Query each context separately, then query without context. The unrestricted query must expose both interpretations.

See also [claim records](../../protocols/knowledge/README.md) and [source trust](../../network/trust/README.md).
