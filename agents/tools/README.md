# Tool registry

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Resolve an operation requested by an agent to an installed, locally approved implementation.

| Contract | Requirement |
|---|---|
| Input | A tool identifier, requested revision, typed arguments and an authorized task context. |
| Output | A validated invocation description with declared side effects and output type, or a refusal reason. |
| Boundary | Reject unknown tools and unexpected arguments. An imported recipe cannot install a new tool or supply a shell command. |

## First acceptance test

Register a read-only metadata tool that accepts a local object ID. Submit a request with a second argument asking for a destination path. Reject the request before invoking the tool.

See also [runtime](../../agents/runtime/README.md) and [skill contracts](../../protocols/skill/README.md).
