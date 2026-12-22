# Development tool adapter

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Connect a selected local project revision to the changed objects and checks relevant to a task.

| Contract | Requirement |
|---|---|
| Input | An explicit workspace scope, baseline and candidate revisions, selected change events and tool capabilities. |
| Output | A bounded local change set with affected object references, revision IDs and uncertainty about dependencies. |
| Boundary | Ignore unapproved roots and disclose incomplete coverage. A change in the workspace invalidates stale comparisons. Identify the checks and planned steps that depend on the changed objects. Flag unknown coverage before reusing an earlier result. |

## First acceptance test

Select one project in a workspace containing two. Edit both while collecting a snapshot. The change set must mention only the selected project and reject any result tied to its older revision.

See also [access control](../../privacy/access-control/README.md) and [coding assistant](../../applications/coding-assistant/README.md).
