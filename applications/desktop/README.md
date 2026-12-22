# Personal desktop application

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Give people an offline place to inspect local knowledge, control participation and compare proposed changes.

| Contract | Requirement |
|---|---|
| Input | A local profile, selected project, available graph snapshot and deliberate user actions. |
| Output | A view of project knowledge, pending decisions, the next proposed action and its cost. Show why a route changed and let the owner accept, defer or decline each action. |
| Boundary | Display the exact release content and destination before export. No account or network should be required to inspect local work. |

## First acceptance test

Start with networking disabled. Open a stored graph, review a proposed release and decline it. Reopen the application and check that the graph is unchanged and the declined packet is absent from the queue.

See also [graph explorer](../../applications/graph-explorer/README.md) and [consent](../../privacy/consent/README.md).
