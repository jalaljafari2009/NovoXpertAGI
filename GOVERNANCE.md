# Governance

[Project](README.md) · [Contribute](CONTRIBUTING.md)

**Proposed rules for the founding phase.** People with write access can merge changes to this repository. That ability gives them no authority over a person's graph, the criteria a community uses to trust evidence, or an independent release. No elected council or global voting system is assumed.

## Who decides what?

| Decision | Proposed process |
|---|---|
| Accept an action or a skill on a device | The owner sets permissions, chooses sources and may refuse an update. Popularity cannot grant permission. |
| Change code or a research result | Publish a focused change and its tests. Seek review from someone other than the author. Keep negative findings available. |
| Change an exchange format, access default or governance rule | Publish a proposal with alternatives, migration steps, privacy implications and a way to opt out. Seek two independent reviews from different groups. |
| Release a seed, a reader or a trust default | Publish the source manifest, build recipe, evaluation summary and rollback reference. Make the defaults replaceable. Each owner chooses whether to install it. |
| Publish or withdraw a community catalogue entry | The catalogue's stewards document the affected versions and evidence. Each recipient decides how to respond locally. |

## Keeping authority contestable

- **Make decisions traceable.** Record the proposal, affected users, evidence, reviewers, relevant affiliations, dissent, outcome, date and conditions for reconsideration in a versioned decision note. Keep confidential evidence private.
- **Limit capture.** Funding, account count, popularity and donated compute confer no extra decision rights. Reviewers disclose conflicts and step aside when their interests prevent independent assessment. If independent review is unavailable, mark the proposal experimental and leave shared defaults unchanged.
- **Keep disagreement useful.** A counterexample can reopen a decision. If a skill works for one language and fails for another, record both scopes. Seek a fresh reviewer before closing an appeal. Keep incompatible versions distinguishable.
- **Protect the right to leave.** Anyone can maintain another implementation or fork under the [MIT license](LICENSE). An interoperability claim should include the format version and reproducible checks.

For an urgent risk, a maintainer may propose a temporary withdrawal in the distribution they control. Record its scope, rationale, owner, expiry and review date. Publish sensitive details only when safe. See [security reporting](SECURITY.md).

## Authority over decisions

The owner chooses the goal, budget, admissible evidence and local bindings. Maintainers review changes to defaults and protocols through the [public change process](docs/governance/README.md). A registry can publish an objection. Only the receiver can promote it locally. A change that makes ordinary offline planning depend on a hosted account or payment fails the [engineering acceptance tests](docs/ORCHESTRATION_PLAN.md).

A publisher's signature would identify a source. It would grant no tool privilege and settle no dispute. Copies of one finding count as one source, and separate lineages may keep disagreeing.

## Independence from the founder

[Design 3.0](docs/DESIGN_3.md) proposes an exit test. With founder services disconnected, two users install from an independent copy, exchange a lesson and process a withdrawal. An unaffiliated maintainer then builds a compatible successor from permitted materials and migrates an existing private journal.

This test has not been run, and one dependency is open today. ERGT, the reader in the design, is private by the owner's decision. The [reader contract](docs/specifications/reader-port.md) lets anyone supply another reader without that code. Until a reader and a seed can be rebuilt by someone else, the project should not claim founder independence.
