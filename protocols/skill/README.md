# Skill contracts

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Describe a reusable recipe in terms that an independent receiver can validate before any execution.

| Contract | Requirement |
|---|---|
| Input | A versioned skill ID, input and output types, preconditions, ordered operations, expected effects, exclusions, resource limits, evidence and rights. |
| Output | A typed recipe with explicit dependencies and an applicability check, or a rejection with the incompatible field. |
| Boundary | Resolve operations only through the local registry. Every dependency and composition must respect the receiver's limits. |

## Relations in the capability graph

| Proposed field | Local interpretation |
|---|---|
| `requires` | Conditions a step needs before it can start. Unknown inputs require evidence. |
| `maintains` | Conditions that must stay true during the step, such as isolation of a staged edit. |
| `produces` | Predicted effects used to find possible routes to the goal. |
| `verifier` | Reference to a versioned check resolved through the receiver's own registry. |

For a catalogue preview, a formatter can produce a draft. A separate check determines whether the draft respects the field role. The [offline example](../../core/orchestration/README.md) illustrates this distinction. The local [Skill record](../../core/orchestration/model.py) includes these four fields. The simulation checks maintained facts at entry and rejects stale decisions. Continuous monitoring remains a runtime requirement. This proposed contract does not change the [existing exchange format](../../docs/specifications/README.md).

**In [Design 3.0, section 7](../../docs/DESIGN_3.md#7-how-experience-becomes-a-skill),** a lesson is not yet a skill. `propose_lesson` in [service.py](../../core/orchestration/service.py) stores a condition, effect, contrast, exception and applicable versions as a proposal without any executable step. Turning a tested lesson into this contract is proposed.

## First acceptance test

Offer a recipe requiring two allowed steps and a third unknown operation. The receiver must reject the entire recipe before starting even the first step.

See also [tool registry](../../agents/tools/README.md) and [skill synthesis](../../core/skill-synthesis/README.md).
