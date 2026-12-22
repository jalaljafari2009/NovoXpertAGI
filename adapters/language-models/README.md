# Language model adapter

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Let a user-selected model clarify an unresolved goal or propose a missing skill. The local planner checks the proposal against the owner’s constraints and available bindings before considering a route.

| Contract | Requirement |
|---|---|
| Input | An approved request, selected local or remote endpoint, allowed context, usage limits and reuse terms. |
| Output | An unverified proposal with model identity, usage counters, provenance and reuse restrictions, or a recorded abstention. |
| Boundary | Require a separate grant for remote calls. Preserve failures in usage accounting and exclude restricted outputs from sharing. |

## First acceptance test

Use a local mock endpoint that returns a plausible but incorrect claim. Check that the claim stays unverified. Disable remote use, make the local endpoint unavailable and verify that no automatic remote call occurs.

See also [consent](../../privacy/consent/README.md) and [claim records](../../protocols/knowledge/README.md).
