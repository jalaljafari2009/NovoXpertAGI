# Learning from experience

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Extract reusable structure from completed work and track which later observations weaken the proposed rule.

| Contract | Requirement |
|---|---|
| Input | A set of authorized episodes, task contexts, provenance links, local outcomes and a separate validation set. |
| Output | A candidate abstraction with its supporting episodes, exclusions, validation results and remaining uncertainties. |
| Boundary | Keep held-out examples out of mining and deduplicate replays of a single episode. Require a separate review before publishing. |

## Separate a counterexample from its use

The [catalogue example](../../research/experiments/orchestration/catalogue.py) applies a predefined rule to a remembered objection. [LocalHistory](../orchestration/evidence.py) records an exclusion by skill, scope and verifier. Replaying the same tuple leaves the set unchanged. The broader experiment should bind each objection to observable conditions, a skill revision and a verifier revision. Record which future choice changed and how the same case fares with the rule disabled. Count harm to previously solved cases as well as gains.

**In [Design 3.0, section 9](../../docs/DESIGN_3.md#9-decide-which-question-is-worth-asking),** learning first diagnoses why a decision failed and only then proposes a question or a lesson. [learning.py](../orchestration/learning.py) implements a fixed diagnosis order and local question drafts with a teacher budget of zero. Extracting rules from episodes, and any learned gain, remain unproven.

## First acceptance test

Supply the same successful trace three times under a two-distinct-episode threshold. It must count once. Add a distinct success, then a failing validation case. Retain the candidate for review with the failure attached.

See also [experience records](../../protocols/experience/README.md) and [skill synthesis](../../core/skill-synthesis/README.md).
