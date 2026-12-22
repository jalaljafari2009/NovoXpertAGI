# Evidence records

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Represent what a test measured and give another participant a way to check the result independently.

| Contract | Requirement |
|---|---|
| Input | Claim revision, prediction reference, method, verifier revision, fixture reference, environment, expected and actual results, provenance and reproduction instructions. |
| Output | A versioned evidence record identifying the claim tested, outcome, limitations and reproducibility status. |
| Boundary | Report unavailable inputs explicitly. Never imply independent verification from a sender's assertion or copied result. |

## First acceptance test

Supply a passing result whose fixture is unavailable to the receiver. Preserve its reported verdict while marking independent replay unavailable. A fresh local run should create a distinct record.

See also [claim records](../../protocols/knowledge/README.md) and [trust assessment](../../network/trust/README.md).
