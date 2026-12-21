# Command-line application

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Provide scriptable local inspection, replay and release review with stable outcomes for automation.

| Contract | Requirement |
|---|---|
| Input | An explicit command, local workspace, selected record or file, and any required authorization. |
| Output | Structured results on standard output, diagnostics on standard error and distinct statuses for success, failed checks and invalid input. |
| Boundary | Keep inspection read-only. Refuse unintended overwrites and unapproved release operations, including in noninteractive sessions. |

## First acceptance test

Replay a passing case, a failing case and a malformed packet. Confirm distinct exit statuses and verify that only the first two leave test observations. Inspecting those observations must create no extra run.

See also [evidence records](../../protocols/evidence/README.md) and [data boundaries](../../privacy/data-boundaries/README.md).
