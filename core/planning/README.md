# Goal-directed planning

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Build a sequence of skill applications by matching the effects of one step to the requirements of the next.

| Contract | Requirement |
|---|---|
| Input | A goal, current state, applicable skill contracts, permission scope and cost limits. |
| Output | A candidate plan with ordered dependencies, predicted effects, failure checks and cost estimates, or an unsatisfied condition. |
| Boundary | Reject plans that require unavailable authority. Recheck preconditions after a state change and before dispatch. |

## First acceptance test

Offer a one-step solution that requires an unauthorized write and a two-step read-only solution. Choose the allowed plan when affordable. When its budget is cut, report the gap and dispatch nothing.

See also [skill contracts](../../protocols/skill/README.md) and [agent orchestration](../../agents/orchestrator/README.md).
