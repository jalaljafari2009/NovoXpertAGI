# Skill contracts

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Describe a reusable recipe in terms that an independent receiver can validate before any execution.

| Contract | Requirement |
|---|---|
| Input | A versioned skill ID, input and output types, preconditions, ordered operations, expected effects, exclusions, resource limits, evidence and rights. |
| Output | A typed recipe with explicit dependencies and an applicability check, or a rejection with the incompatible field. |
| Boundary | Resolve operations only through the local registry. Every dependency and composition must respect the receiver's limits. |

## First acceptance test

Offer a recipe requiring two allowed steps and a third unknown operation. The receiver must reject the entire recipe before starting even the first step.

See also [tool registry](../../agents/tools/README.md) and [skill synthesis](../../core/skill-synthesis/README.md).
