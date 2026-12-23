# Skill synthesis

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Turn an observed pattern into a bounded program that can be replayed against fresh examples.

| Contract | Requirement |
|---|---|
| Input | Typed examples, permitted primitive operations, exclusions, a search budget and a separate test suite. |
| Output | A candidate skill with ordered steps and test results, or an explicit reason for abstaining. |
| Boundary | Charge every primitive within a composition against the budget. Check the complete sequence on fresh inputs. |

## From candidate to capability

Derive a proposed [skill contract](../../protocols/skill/README.md) from approved episodes. State which facts each step requires, which must remain true and which effect the verifier should test. Apply the receiving node’s own exclusions and local bindings. An unavailable checker leaves a candidate open for study and ineligible for verified execution.

**In [Design 3.0, section 7](../../docs/DESIGN_3.md#7-how-experience-becomes-a-skill),** synthesis builds a few rival explanations, looks for the cheapest case that separates them and keeps the simplest survivor with its guard and exception. This is proposed. The rehearsal compares rules written by hand, and no rule has been induced.

## First acceptance test

Learn a recipe that folds letter case and joins words with hyphens. Add a held-out identifier where letter case matters. Reject general use for identifiers even if both primitives individually pass their own tests.

See also [skill contracts](../../protocols/skill/README.md) and [learning](../../core/learning/README.md).
