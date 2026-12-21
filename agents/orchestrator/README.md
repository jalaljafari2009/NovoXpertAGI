# Agent orchestration

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Dispatch the next authorized step of a plan and return its observed outcome to the local world model.

| Contract | Requirement |
|---|---|
| Input | A plan revision, dependency graph, available workers, granted capabilities and remaining budget. |
| Output | A dispatch decision with a scoped task ID, or a request to revise the plan with the unmet condition. |
| Boundary | Cancel dependent work on failure or withdrawal of authority. A worker's own success claim requires an independent check. |

## First acceptance test

Use a three-step plan where the final step requires the first two. Have the first worker report success while its verification fails. Record the discrepancy and confirm that the final step never starts.

See also [planner](../../core/planning/README.md) and [runtime](../../agents/runtime/README.md).
