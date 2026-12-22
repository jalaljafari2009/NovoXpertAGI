# Test runner adapter

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Convert an opted-in test process result into an observation with enough context to interpret the outcome.

**Implemented in part.** [fixture.py](../test_runners/fixture.py) provides `to_observation` and the behavioral check used by the [M3 patch preview](../../applications/cli/README.md). The importable package uses an underscore. This directory keeps the contract.

| Contract | Requirement |
|---|---|
| Input | Local suite alias, environment reference, exit status and counts of executed, failed and skipped checks when available. |
| Output | A local observation distinguishing pass, failure, skipped, interrupted and unknown outcomes. |
| Boundary | Keep source text and raw logs out of the observation. A bare zero exit status supplies no proof that tests actually ran. |

## First acceptance test

Feed two successful process exits to the adapter. One ran ten passing checks and the other skipped every check. Only the first should generate a genuine pass observation. A plan requiring the skipped checks must remain incomplete.

See also [experience records](../../protocols/experience/README.md) and [evidence records](../../protocols/evidence/README.md).
