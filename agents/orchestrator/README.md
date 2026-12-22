# Agent orchestration

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Dispatch the next authorized step of a plan and return its observed outcome to the local world model.

| Contract | Requirement |
|---|---|
| Input | A plan revision, dependency graph, available workers, granted capabilities and remaining budget. |
| Output | A dispatch decision with a scoped task ID, or a request to revise the plan with the unmet condition. |
| Boundary | Cancel dependent work on failure or withdrawal of authority. A worker's own success claim requires an independent check. |

## Decision boundary

The [local core](../../core/orchestration/README.md) selects the next capability from the owner’s goal and evidence. The dispatcher checks the current grant, resolves a local worker and delegates one step. A worker may return a draft or request missing input. It cannot change the goal, expand its authority or mark a prediction verified.

[dispatch.py](dispatch.py) demonstrates in-process dispatch on synthetic inputs. It validates the remaining bindings before running the first worker. A stale receipt or an exception from a worker or checker cannot certify a skill or establish a counterexample. Process isolation, distributed workers and durable cancellation remain proposed. For a future asynchronous worker, tie each result to the exact plan revision and task ID. Keep a late result for review without allowing it to reactivate a cancelled branch.

## First acceptance test

Use a three-step plan where the final step requires the first two. Have the first worker report success while its verification fails. Record the discrepancy and confirm that the final step never starts.

See also [planner](../../core/planning/README.md) and [runtime](../../agents/runtime/README.md).
