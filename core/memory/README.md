# Local memory

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Retrieve experiences for a task while preserving which project, revision and permissions made them relevant.

| Contract | Requirement |
|---|---|
| Input | A project scope, task description, allowed collections, revision range and result limit. |
| Output | Ranked references to earlier episodes, relevant objections and related claims with the observable conditions, skill and verifier revisions behind each match. |
| Boundary | Filter by current permissions before ranking. Exclude inaccessible records from result counts and summaries. |

## First acceptance test

Put an identical task title in private projects A and B. Request the top five experiences with access only to A. Verify that B changes neither the result set nor the reported count.

See also [private storage](../../privacy/local-vault/README.md) and [experience records](../../protocols/experience/README.md).
