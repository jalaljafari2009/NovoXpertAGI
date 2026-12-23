# Goal-directed planning

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Build a temporary execution graph by matching the effects of eligible skills to unmet conditions in the owner’s goal.

| Contract | Requirement |
|---|---|
| Input | A goal, current state, applicable skill contracts, permission scope and cost limits. |
| Output | A candidate plan with ordered dependencies, predicted effects, failure checks and cost estimates, or an unsatisfied condition. |
| Boundary | Reject plans that require unavailable authority. Recheck preconditions after a state change and before dispatch. |

## Plan from effects

The [offline planner](../orchestration/planning.py) illustrates search over declared positive effects. In the wider design, trace each required result back to one or more producers, then check which prerequisites hold in the current world view. Reject an unsupported cycle. Include the cost of the final verifier in every candidate route.

Keep a dependency list for each step. If the schema changes, discard drafts that depended on that schema, preserve unrelated verified work and reconsider the next step. A projected effect may justify considering a path. Confirm completion only when a fresh check passes for the resulting state.

**In [Design 3.0, section 8](../../docs/DESIGN_3.md#8-the-graph-directs-the-agents),** a plan justifies one next action, and the planner runs again after each recorded observation. The [rehearsal service](../orchestration/service.py) implements this for one invented case.

## First acceptance test

Offer a one-step solution that requires an unauthorized write and a two-step read-only solution. Choose the allowed plan when affordable. When its budget is cut, report the gap and dispatch nothing.

See also [skill contracts](../../protocols/skill/README.md) and [agent orchestration](../../agents/orchestrator/README.md).
