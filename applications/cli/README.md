# Command-line application

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Provide scriptable local inspection, replay and release review with stable outcomes for automation.

| Contract | Requirement |
|---|---|
| Input | An explicit command, local workspace, selected record or file, and any required authorization. |
| Output | Structured results on standard output, diagnostics on standard error and distinct statuses for success, failed checks and invalid input. |
| Boundary | Keep inspection read-only. Refuse unintended overwrites and unapproved release operations, including in noninteractive sessions. |

## Editor adapter

The [one-request worker](editor_worker.py) and [review projection](editor_review.py) implement the [VS Code preview](../vscode/README.md) with an isolated interpreter and the existing planner. Its input and release boundaries are in the [integration plan](../../docs/CLAUDE_VSCODE_PLAN.md).

## Local example

Run `python -B scripts/orchestration_demo.py` from the repository root to inspect the [catalogue example](../../scripts/orchestration_demo.py). This is a demonstration of local planning. The general inspection and release commands above are proposed.

## First acceptance test

Replay a passing case, a failing case and a malformed packet. Confirm distinct exit statuses and verify that only the first two leave test observations. Inspecting those observations must create no extra run.

See also [evidence records](../../protocols/evidence/README.md) and [data boundaries](../../privacy/data-boundaries/README.md).
