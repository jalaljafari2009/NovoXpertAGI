# Private coding assistant

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Use the local world model to propose a small software change and explain which checks could refute it.

| Contract | Requirement |
|---|---|
| Input | A developer's goal, selected revision, allowed files, existing skills, test budget and approval scope. |
| Output | A plan of required checks, a staged change proposal with affected files, assumptions, test outcomes and an explicit apply decision. If planning stalls, report the missing observation, skill, grant or budget. |
| Boundary | Keep changes in an isolated copy until approved. Stop if the source revision changes or permissions no longer cover the edit. |

**In [Design 3.0, section 3](../../docs/DESIGN_3.md#3-the-first-useful-session),** the first release offers Check My Fix, Remember This and Continue Elsewhere for a few recurring faults. The [VS Code preview](../vscode/README.md) implements limited local versions. Checking real code through an ERGT reader is unresolved, because no such reader exists.

## First acceptance test

Propose a retry fix and pass the duplicate-delivery test. Supply a second case with two distinct events sharing a key. Surface the failed case and verify that the original project remains unchanged.

See also [world model](../../core/world-model/README.md) and [development tools](../../adapters/development-tools/README.md).
