# Local trust assessment

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Estimate how much weight to give a claim within one context and explain which sources support that assessment.

| Contract | Requirement |
|---|---|
| Input | Claim and evidence references, provenance relationships, counterexamples, withdrawals and local trust preferences. |
| Output | An assessment with reasons, shared-source groups, independent observations and unresolved objections. |
| Boundary | Count dependent reports together. Treat unknown independence as uncertain. A score never overrides access restrictions. |

## First acceptance test

Provide twenty mirrors of one test result and an independent counterexample in a second context. Count one original supporting run, retain the objection and prevent a blanket endorsement across both contexts. Changing a trust preference cannot create a worker grant.

See also [knowledge](../../core/knowledge/README.md) and [evidence records](../../protocols/evidence/README.md).
