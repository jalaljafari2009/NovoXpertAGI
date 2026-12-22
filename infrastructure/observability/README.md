# Local measurement

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Measure the full cost of learning and reusing a skill, including failed runs and verification work.

| Contract | Requirement |
|---|---|
| Input | Per-stage counters for model calls, elapsed time, processor time, transferred bytes, outcomes and any measured energy. Separate graph traversal, planning, replanning, worker attempts and verification. Label declared action costs separately from measured resources. |
| Output | Local totals by task and stage, with unavailable measurements explicitly marked unknown. |
| Boundary | Disable telemetry export by default. Reject raw prompts, source text, file paths and high-cardinality private identifiers in shared summaries. |

## First acceptance test

Process one successful job and one stopped job that both used model calls. Confirm both contribute to the cost totals. With no energy meter, the report must label energy unknown.

See also [consent](../../privacy/consent/README.md) and [deployment](../../infrastructure/deployment/README.md).
