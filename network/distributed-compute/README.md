# Voluntary distributed computation

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Let a participant contribute a bounded local verification run on public, reproducible inputs.

| Contract | Requirement |
|---|---|
| Input | An approved task description, public fixtures, a verifier revision, a local operation allowlist, an active compute grant and resource caps. The participant selects the local execution plan. |
| Output | A local result, measured resource use and a candidate evidence record for separate release review. |
| Boundary | Compute permission grants no access to private projects and no permission to publish. Enforce a local stop control. |

## First acceptance test

Start a synthetic job, cancel it before completion and verify that work stops. Confirm that no result leaves the machine and no successful reproduction is recorded for the cancelled job.

See also [consent](../../privacy/consent/README.md) and [runtime](../../agents/runtime/README.md).
