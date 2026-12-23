# Graph reasoning

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Construct inspectable arguments from relationships whose preconditions hold in the current context.

| Contract | Requirement |
|---|---|
| Input | A question, scoped graph revision, allowed inference rules and traversal budget. |
| Output | An answer or abstention with the supporting path, conflicting paths, assumptions and budget consumed. |
| Boundary | A circular argument supplies no independent evidence. Tag hypotheses and distinguish them from observed facts. |

## Explain the missing condition

Work backward from the owner's success criterion. Label the reason a path cannot continue so the owner or planner can choose an appropriate response.

| Gap | Response |
|---|---|
| Missing observation | Find an approved measurement or ask one specific question. |
| Disputed evidence | Preserve both claims and propose an experiment that distinguishes them. |
| Missing skill or local implementation | Report the required effect and any unresolved dependency. |
| Missing authority | Seek an already permitted path or stop and explain the required grant. |
| Insufficient budget | Return the estimated shortfall and stop. |

These are proposed responses. In the [offline planner](../orchestration/planning.py), a blocked decision can list several rejected alternatives. They can include `missing`, `disputed`, `permission`, `binding` and `counterexample`. Inspect each in its branch before asking the owner for anything. A search that hits `search_limit` leaves reachability unresolved.

**In [Design 3.0, section 6](../../docs/DESIGN_3.md#6-a-correction-must-reach-the-right-decisions),** all conditions of a path must hold together: versions that overlap only in pairs do not make a valid route. `joint_versions` in [service.py](../orchestration/service.py) implements this check for version sets declared by the caller. Conditions carried on every edge are proposed.

## First acceptance test

Provide only two rules, A implies B and B implies A. Asking for B must yield an abstention. Add an observation of A and check that the explanation for B points back to that observation.

See also [scoped knowledge](../../core/knowledge/README.md) and [planning](../../core/planning/README.md).
