# Graph explorer

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Trace a decision across the [three local views](../../docs/architecture/README.md). Show which observation supported a prerequisite, which capability offered the effect and which step the planner selected. Highlight competing evidence and its scope.

| Contract | Requirement |
|---|---|
| Input | An authorized graph view, selected node, revision, allowed edge types and traversal limit. |
| Output | A bounded subgraph with supporting and opposing paths, source references and visible uncertainty. |
| Boundary | Respect access limits before traversal. Clearly indicate truncation without exposing counts or labels from hidden collections. |

## First acceptance test

Open a claim with two supporting paths and one accessible counterexample. Follow the objection to its source, switch to a revision predating the objection and verify that the visible history changes accordingly.

See also [reasoning](../../core/reasoning/README.md) and [access control](../../privacy/access-control/README.md).
