# Working independently, anywhere

[Task board](TASKS.md) · [Design 3.0](V3.md) · [Contributing](../CONTRIBUTING.md) · [First contributor](CONTRIBUTOR_ONE.md) · [Status](STATUS.md) · [Migration record](MIGRATION.md)

**A first-class objective of design 3.0.** People in different countries, time zones and organizations must be able to improve one part of NovoXpertAGI without waiting for each other, without a central server and without access to anyone's private data. The architecture is split so that each part has a written contract, its own tests and a small, checked set of dependencies. Collaboration happens through pull requests and portable files, never through a shared account.

## Modules you can own

Each lane can be developed, tested and reviewed on its own. The dependency rule is enforced by [test_v3_modularity.py](../tests/reproducibility/test_v3_modularity.py).

| Lane | Code | Contract | Own tests | May import |
|---|---|---|---|---|
| Reader boundary | [reader.py](../core/orchestration/reader.py) | [ReaderPort](specifications/reader-port.md) | [test_reader.py](../tests/unit/test_reader.py) | standard library |
| World journal | [world.py](../core/orchestration/world.py) | Stable key plus digest, [design 3.0](V3.md) | [test_world.py](../tests/integration/test_world.py), [test_world_roots.py](../tests/integration/test_world_roots.py) | index |
| Shape of a record | [shape.py](../core/orchestration/shape.py) | One check for storing and reading. A wrong shape supports nothing and is named. A damaged doubt still holds its rule | [test_unusual_payload.py](../tests/integration/test_unusual_payload.py) | standard library |
| Index of the world journal | [index.py](../core/orchestration/index.py) | Derived lookup tables. Every answer is the same without them | [test_world_index.py](../tests/integration/test_world_index.py) | standard library |
| Exchange | [exchange.py](../core/orchestration/exchange.py) | Data-only records, withdrawal floors | [test_exchange.py](../tests/integration/test_exchange.py) | world |
| Learning | [learning.py](../core/orchestration/learning.py) | Diagnose before asking, teacher budget 0 | [test_v3_service.py](../tests/integration/test_v3_service.py) | world |
| Composition | [composition.py](../core/orchestration/composition.py) | Supported records only, one question from a failed derivation | [test_fact_loop.py](../tests/integration/test_fact_loop.py) | world |
| Reader bridge | [world_bridge.py](../adapters/readers/world_bridge.py) | One proposed record per relation, provider label kept, code readings only support after admission | [test_fact_loop.py](../tests/integration/test_fact_loop.py), [test_code_admission.py](../tests/integration/test_code_admission.py) | reader, world, profile |
| Rehearsal fixtures | [rehearsal.py](../core/orchestration/rehearsal.py) | Fixture provider only | [test_v3_service.py](../tests/integration/test_v3_service.py) | reader |
| Service | [service.py](../core/orchestration/service.py) | Three actions, one route | [test_v3_service.py](../tests/integration/test_v3_service.py) | reader, rehearsal, world, M0 planner and dispatcher |
| CLI and editor | [v3.py](../applications/cli/v3.py), [applications/vscode](../applications/vscode/README.md) | Same result through both routes | [test_v3_service.py](../tests/integration/test_v3_service.py), Node tests | service |
| Research | [V3 study](../research/benchmarks/v3-transfer-v1/protocol.md) | Frozen before data | [test_v3_manifest.py](../tests/reproducibility/test_v3_manifest.py) | nothing from the product |
| ERGT reader | The [ERGT repository](https://github.com/jalaljafari2009/ERGT) | ReaderPort | Its own tests | not applicable |

A reader written by anyone, in any language, can plug in through the JSON contract. It does not need this repository's code and this repository does not need its weights.

## Rules that keep work independent

1. **Change one lane per pull request.** Touch another lane only through its documented contract. If a contract must change, change the contract page and its tests in the same pull request and say so in the title.
2. **No hidden coupling.** Do not import across lanes outside the table. Do not share a database between lanes except through `world.py`. Do not read the editor reminder store or the M1 journal from V3 code.
3. **Everything runs offline on invented data.** A reviewer anywhere can reproduce your result with Python 3.10+, Git and Node 22+, using `python -B scripts/check.py`. No account, key, download or service is needed.
4. **Provider labels travel with results.** A fixture result says `fixture`. A missing reader says `unavailable`. Never smooth this over for a demo.
5. **Private stays private.** No personal data, credentials, private checkpoints or noncommercial datasets in the tree. Use `\uXXXX` escapes for non-Latin test data.
6. **English for project text,** any language or script for test data. Short sentences help readers who use translation tools.

## Working across time zones

- Write the status of your work into the pull request, not into a chat: what changed, which tests ran, which failed, what is next. Someone twelve hours away should be able to continue without asking.
- Prefer small pull requests that a reviewer can check in one sitting. A draft pull request is a good way to claim a lane early.
- Record decisions in the [migration record](MIGRATION.md) or the [status page](STATUS.md) in the same pull request. A decision that exists only in a conversation does not exist.
- Two people on the same lane coordinate on the pull request. If two branches implement the same behavior, compare their tests and keep one canonical implementation, crediting both authors.

## Reserved work

Evaluation step 2 (mixed replay, [issue #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2)) is the contribution in [PR #29](https://github.com/jalaljafari2009/NovoXpertAGI/pull/29). It is in `main` since 24 December 2026, unchanged and with its authorship and history, and its replay reproduces byte for byte. Do not start a second implementation. M4 starts with a reviewed design proposal. Independent evaluation families under [issue #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9) must come from someone who did not design the policy.

## Twelve contribution routes (proposed)

These map the [twelve worktree lanes](worktrees.md) to first tasks under design 3.0. A volunteer needs one checkout and can take one task or several. Recheck the status page before starting: some rows already have a rehearsal on the migration branch, and the next useful step is then a fresh failure case or a second reviewer.

| Existing lane | First independently testable contribution | Consumer or reviewer | Already in the rehearsal |
|---|---|---|---|
| Foundation | Version 1 of a proposed reading with scope, directed roles, evidence locator, ambiguity, reader identity and provider mode. Reject incompatible versions. | World model, ERGT reader | [ReaderPort](specifications/reader-port.md) |
| World model | Replay a synthetic correction and withdrawal. Keep a separate witness and an unrelated scope. | Reasoning | [test_world.py](../tests/integration/test_world.py) |
| Learning | Tell missing private evidence from a missing general rule. Draft a contrast question only for the latter. Zero external calls. | Verification | [learning.py](../core/orchestration/learning.py) |
| Reasoning | Pick the next feasible local check when a worker disappears. Refuse a route with no joint version. | Agents | [test_v3_service.py](../tests/integration/test_v3_service.py) |
| Causality | Hold the rule fixed and change one binding, then the converse. Record unchanged decisions too. | Learning, research | [test_causality.py](../tests/integration/test_causality.py) |
| Agents | Revoke authority after planning. Observe zero dispatches and reject a late worker reply. | Privacy | Revocation case |
| Network | Deliver a withdrawal before its lesson. Restart and reject a stale replay. | World model | [test_exchange.py](../tests/integration/test_exchange.py) |
| Privacy | Bind export approval to exact bytes and destination. Changing either voids consent. | Desktop, network | Handoff case |
| Verification | Check the retry fixture with an independent balance. Equal receipts alone stay unknown. | World model, learning | Receipt case |
| Benchmarks | Have a second reviewer rerun the step 2 replay. Reserve sealed task design for an eligible volunteer under issue #9. | Independent evaluation | Step 2 integrated from PR #29 |
| Desktop | Show uncertainty and the next check in the editor. Verify cancellation and parity with the CLI. | Product integration | Rehearsal command, real Windows host |
| Papers | Reproduce one public case on a clean checkout. Record command, limitation, failure and exact revision. | New contributors | Not started |

Real geometry construction is developed in the [ERGT repository](https://github.com/jalaljafari2009/ERGT). Every other lane can run against the labelled fixtures without that code, weights, accounts, model calls or a GPU. A real software reader is still needed to validate reading quality.

## Tracking a task (proposed)

Use the [task board](TASKS.md), the status page and issues. Do not start another tracker. Each task has a stable ID; put it at the start of your pull request title. A claim coordinates work and creates no permanent ownership. Check for an open pull request before starting a second implementation.

| Field | Minimum content |
|---|---|
| Identity | Issue or proposal ID, expected behaviour, the credit the contributor chooses |
| Coordination | State, volunteer, a different reviewer, base revision, topic branch, affected paths, shared sections |
| Dependencies | Contract version, predecessor, downstream consumer, what fixtures already cover |
| Evidence | Example, counterexample, exact command, expected result, skipped checks, rollback |
| Handoff | Last checkpoint, next action, blocker, link to the draft or pull request |

States: ready, active, in review, blocked, integrated, available for handoff. Only a maintainer marks work integrated, after checking the landed change. If a volunteer leaves, keep their credit, last passing revision and remaining task. Changes to protocols, permissions or governance follow the proposed governance process with two independent reviews from different groups. The owner decides on merges into `main`.

## Integrating a parallel branch

Follow the checklist in the [migration record](MIGRATION.md#integrating-parallel-branches-into-design-30). Never rebase, force-push or delete someone else's branch. Integrate on a new review branch so the original history and authorship stay intact.
