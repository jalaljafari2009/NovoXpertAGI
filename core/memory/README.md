# Local memory

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Retrieve experiences for a task while preserving which project, revision and permissions made them relevant.

| Contract | Requirement |
|---|---|
| Input | A project scope, task description, allowed collections, revision range and result limit. |
| Output | Ranked references to earlier episodes, relevant objections and related claims with the observable conditions, skill and verifier revisions behind each match. |
| Boundary | Filter by current permissions before ranking. Exclude inaccessible records from result counts and summaries. |

**In [Design 3.0, section 5](../../docs/DESIGN_3.md#5-how-the-graph-comes-into-existence),** retrieval may suggest records to compare, but a match never proves that two mentions are the same thing. Today `World.project` in [world.py](../../core/orchestration/world.py) filters by owner and scope only. Ranked retrieval is proposed.

## First acceptance test

Put an identical task title in private projects A and B. Request the top five experiences with access only to A. Verify that B changes neither the result set nor the reported count.

See also [private storage](../../privacy/local-vault/README.md) and [experience records](../../protocols/experience/README.md).
