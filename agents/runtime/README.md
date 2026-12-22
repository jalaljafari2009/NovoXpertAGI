# Isolated agent runtime

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Run one approved task in a disposable environment with a clear completion or termination reason.

| Contract | Requirement |
|---|---|
| Input | A task ID, approved implementation, read-only inputs, allowed output locations, resource limits and cancellation signal. |
| Output | A completion record containing exit state, resource use and references to staged outputs. |
| Boundary | Enforce time, memory and access limits. Keep writes isolated until a separate decision allows their application. |

## Execution boundary

The [catalogue demonstration](../../scripts/orchestration_demo.py) uses local simulated workers. A production isolation test must run separately. While an action is active, monitor the conditions its skill contract requires to remain true. If one fails, cancel the task, retain the reason and withhold staged outputs from dependent steps.

## First acceptance test

Run a fixture that writes to its staging area and then exceeds its time allowance. Terminate it, report the timeout and verify that no staged change appears in the original workspace.

See also [agent permissions](../../agents/permissions/README.md) and [tool registry](../../agents/tools/README.md).
