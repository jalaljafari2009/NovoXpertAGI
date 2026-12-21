# Graph reasoning

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Construct inspectable arguments from relationships whose preconditions hold in the current context.

| Contract | Requirement |
|---|---|
| Input | A question, scoped graph revision, allowed inference rules and traversal budget. |
| Output | An answer or abstention with the supporting path, conflicting paths, assumptions and budget consumed. |
| Boundary | A circular argument supplies no independent evidence. Tag hypotheses and distinguish them from observed facts. |

## First acceptance test

Provide only two rules, A implies B and B implies A. Asking for B must yield an abstention. Add an observation of A and check that the explanation for B points back to that observation.

See also [scoped knowledge](../../core/knowledge/README.md) and [planning](../../core/planning/README.md).
