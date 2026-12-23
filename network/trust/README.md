# Local trust assessment

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Estimate how much weight to give a claim within one context and explain which sources support that assessment.

| Contract | Requirement |
|---|---|
| Input | Claim and evidence references, provenance relationships, counterexamples, withdrawals and local trust preferences. |
| Output | An assessment with reasons, shared-source groups, independent observations and unresolved objections. |
| Boundary | Count dependent reports together. Treat unknown independence as uncertain. A score never overrides access restrictions. |

**In [Design 3.0, section 11](../../docs/DESIGN_3.md#11-a-global-graph-without-a-central-owner),** many copies of one finding count as one source. Today `World.promote` in [world.py](../../core/orchestration/world.py) only requires evidence from a differently named origin. It cannot recognize a copy republished under another name.

## First acceptance test

Provide twenty mirrors of one test result and an independent counterexample in a second context. Count one original supporting run, retain the objection and prevent a blanket endorsement across both contexts. Changing a trust preference cannot create a worker grant.

See also [knowledge](../../core/knowledge/README.md) and [evidence records](../../protocols/evidence/README.md).
