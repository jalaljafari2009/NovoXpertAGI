# Learning from experience

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Extract reusable structure from completed work and track which later observations weaken the proposed rule.

| Contract | Requirement |
|---|---|
| Input | A set of authorized episodes, task contexts, provenance links, local outcomes and a separate validation set. |
| Output | A candidate abstraction with its supporting episodes, exclusions, validation results and remaining uncertainties. |
| Boundary | Keep held-out examples out of mining and deduplicate replays of a single episode. Require a separate review before publishing. |

## First acceptance test

Supply the same successful trace three times under a two-distinct-episode threshold. It must count once. Add a distinct success, then a failing validation case. Retain the candidate for review with the failure attached.

See also [experience records](../../protocols/experience/README.md) and [skill synthesis](../../core/skill-synthesis/README.md).
