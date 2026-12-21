# Skill synthesis

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Turn an observed pattern into a bounded program that can be replayed against fresh examples.

| Contract | Requirement |
|---|---|
| Input | Typed examples, permitted primitive operations, exclusions, a search budget and a separate test suite. |
| Output | A candidate skill with ordered steps and test results, or an explicit reason for abstaining. |
| Boundary | Charge every primitive within a composition against the budget. Check the complete sequence on fresh inputs. |

## First acceptance test

Learn a recipe that folds letter case and joins words with hyphens. Add a held-out identifier where letter case matters. Reject general use for identifiers even if both primitives individually pass their own tests.

See also [skill contracts](../../protocols/skill/README.md) and [learning](../../core/learning/README.md).
