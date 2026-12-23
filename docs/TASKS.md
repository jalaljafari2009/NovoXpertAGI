# Task board: what is done and what you can take

[Status](STATUS.md) · [Collaboration guide](COLLABORATION.md) · [First contributor](CONTRIBUTOR_ONE.md) · [Design 3.0](V3.md) · [Migration record](MIGRATION.md)

**Start here.** This is the single list of project work. Every task has a stable ID, a state, what it waits for and a check that says when it is done. Anyone, anywhere, can pick a `ready` task and finish it alone with one checkout, offline, on invented data. You do not need to ask first. The [status page](STATUS.md) keeps the evidence and history behind each row. The [collaboration guide](COLLABORATION.md) explains lanes, contracts and the task fields.

[test_task_board.py](../tests/reproducibility/test_task_board.py) checks this page: IDs are unique, states are known, every `done` row links its evidence and every `ready` row has a done-when check.

## How to take a task

1. Check this page and the open pull requests for the task ID. If a draft pull request already names it, join that pull request instead of starting a second implementation.
2. Claim it with a draft pull request or an issue comment whose title starts with the task ID, for example `T07: family-level intervals`. A claim coordinates work. It is not ownership. A claim with no update for 14 days is open again.
3. Work on a topic branch from the latest `main`. Change one lane, through its contract. Run `python -B scripts/check.py` and the task's own check.
4. In the pull request, fill the [task fields](COLLABORATION.md#tracking-a-task-proposed): what changed, the exact commands, what failed, what you skipped and the next step. Change this row's state to `in review` in the same pull request.
5. A different person reviews. Only a maintainer marks a row `done`, after checking the landed change, and moves your evidence link into it. If you stop, write the last passing revision and the next action in the pull request. Your credit stays.

## States

| State | Meaning |
|---|---|
| `done` | Landed or recorded with evidence. A second reviewer is still welcome |
| `ready` | Can start now. Everything it needs exists |
| `waiting` | Waits for the task named in "Needs first". Design work may start, without merging |
| `blocked` | Needs something no contributor can provide yet, named in the row |
| `owner` | A decision only the project owner makes. Contributors may prepare material |
| `reserved` | Kept for a named contribution or a person with a required independence |
| `in review` | A pull request exists and waits for a different reviewer |

## Product and editor

| ID | Task | State | Needs first | Done when | Links |
|---|---|---|---|---|---|
| T01 | M0 to M3: planner, journal, view, patch preview | `done` | | `python -B scripts/orchestration_demo.py --check` | [Engineering plan](ORCHESTRATION_PLAN.md) |
| T02 | Three-action VS Code preview | `done` | | `node --test tests/editor/actions.test.cjs` | [Editor plan](CLAUDE_VSCODE_PLAN.md) |
| T03 | E1 on Windows, including the native Forget modal and the design 3.0 rehearsal command | `done` | | All [host_e1](../tests/editor/host_e1.cjs) phases pass from the rebuilt VSIX | [E1 records](CLAUDE_VSCODE_PLAN.md#e1--first-review-prove-the-installed-experience) |
| T04 | E1 on macOS | `ready` | A macOS desktop | Phases `first`, `other`, `restart`, `limits`, `restricted`, `v3` and `forget` pass from the rebuilt VSIX; one record row added | [Editor plan](CLAUDE_VSCODE_PLAN.md) |
| T05 | E1 on Linux | `ready` | A Linux desktop | The same phases pass; one record row added | [Editor plan](CLAUDE_VSCODE_PLAN.md) |
| T06 | Press the progress Cancel button of the V3 rehearsal in a real host | `in review` | | A slowed worker is cancelled from the notification and no draft opens. Met on Windows; the longer test phase passed 8 of 12 runs | [E1 records](CLAUDE_VSCODE_PLAN.md#e1--first-review-prove-the-installed-experience), [host_e1](../tests/editor/host_e1.cjs) |
| T17 | E2 preparation: a volunteer instruction page and an opt-in coarse-count sheet | `in review` | | Two documents in a pull request; nobody is contacted | [Volunteer guide](E2_VOLUNTEER_GUIDE.md), [count sheet](E2_COUNT_SHEET.md) |
| T18 | E2 pilot with 12 volunteers | `owner` | T17 | The owner recruits and records consent | [Status](STATUS.md#blocked-now-and-why) |
| T19 | E3 and E4: wider release, Marketplace, signing | `blocked` | T18 shows a reason | Owner decisions recorded | [Status](STATUS.md#decisions-that-stay-with-the-project-owner) |

## Evaluation and research

| ID | Task | State | Needs first | Done when | Links |
|---|---|---|---|---|---|
| T07 | Evaluation step 1: frozen development protocol and manifest | `done` | | `python -B research/benchmarks/skill-transfer-v1/generate.py --check` | [Protocol](../research/benchmarks/skill-transfer-v1/protocol.md) |
| T08 | Evaluation step 2: mixed replay at equal budget, by its PR #29 author | `in review` | Owner merge of PR #29 | `python -B research/experiments/skill-transfer/lab/mixed_replay.py --check` | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md), [PR #29](https://github.com/jalaljafari2009/NovoXpertAGI/pull/29) |
| T09 | Second reviewer reruns the step 2 replay on a clean checkout | `ready` | A person other than the author | Byte-identical `--check` and a short report of command, revision and result | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md), [automated rerun, not a substitute](../research/reproductions/2026-12-24-b1f1003-t09-t22.md) |
| T10 | Step 3: family-level paired intervals with a cluster bootstrap | `in review` | | A script with `--check` and a test; one interval per policy and cap on the wrapped suite, counts per family | [Intervals](../research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md), [Issue #6](https://github.com/jalaljafari2009/NovoXpertAGI/issues/6) |
| T32 | Step 3, second part: intervals for the five frozen mixes, including unrelated tasks | `ready` | | A script with `--check` and a test; the text says how nested mixes and few clusters limit the intervals | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md) |
| T11 | Three independent task families | `reserved` | Someone who did not design the policies | Families committed with sealed digests and a manifest test | [Issue #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9) |
| T12 | M4 design proposal, documents only | `in review` | | The owner approves the proposal | [Proposed reuse policy](specifications/reuse-policy.md) |
| T13 | M4 policy table on development data | `waiting` | T12 approved, then T32 | Tests for reuse, investigate and abstain | [Roadmap](CLAUDE_ROADMAP.md) |
| T14 | M5 exchange proposal: claim format and privacy tests | `in review` | | The owner approves the proposal | [Proposed claim format](specifications/exchange-claim.md) |
| T15 | M5 exchange between simulated owners | `waiting` | T14 approved | Withdrawal and replay tests pass with no transport | [Exchange](../core/orchestration/exchange.py) |
| T16 | M6 harness checks with the study labelled pending; M7 | `blocked` | T11, T13, T15 | Harness tests only; no held-out claim | [Roadmap](CLAUDE_ROADMAP.md) |
| T20 | Design 3.0 100-record audit | `blocked` | A source the owner permits, a second labeller, 20 controls | 100 records labelled twice with agreement reported | [V3 study](../research/benchmarks/v3-transfer-v1/protocol.md) |
| T21 | A software reader that reads code through the ReaderPort JSON contract, in any language | `in review` | | Its responses validate against the contract and it reports `unavailable` honestly | [ReaderPort](specifications/reader-port.md), [test_ast_reader.py](../tests/unit/test_ast_reader.py) |
| T22 | Reproduce one public case of the papers on a clean checkout | `in review` | | Command, revision, limitation and any failure recorded | [Rerun record](../research/reproductions/2026-12-24-b1f1003-t09-t22.md) |

## Design 3.0 lanes

Each lane already has a rehearsal on invented data. The next useful step is a new failure case with its test, or a second reviewer. See the [twelve routes](COLLABORATION.md#twelve-contribution-routes-proposed).

| ID | Task | State | Needs first | Done when | Links |
|---|---|---|---|---|---|
| T23 | Reader boundary, world journal, exchange, learning and service rehearsal | `done` | | `python -B applications/cli/v3.py status` and the seven suites | [Design 3.0](V3.md) |
| T24 | Causality: hold the rule fixed and change one binding, then the converse | `in review` | | A test records changed and unchanged decisions | [test_causality.py](../tests/integration/test_causality.py) |
| T25 | Agents: revoke authority after planning, zero dispatches, reject a late reply | `in review` | | A failing-then-passing test in the service suite | [test_v3_service.py](../tests/integration/test_v3_service.py) |
| T26 | Network: withdrawal delivered before its lesson, stale replay after restart | `in review` | | A new case in the exchange tests | [test_exchange.py](../tests/integration/test_exchange.py) |
| T27 | Privacy: changing bytes or destination voids export approval, in the editor handoff too | `in review` | | A test per route | [test_export_approval.py](../tests/privacy/test_export_approval.py), [actions.test.cjs](../tests/editor/actions.test.cjs) |
| T28 | A real ERGT reader behind `NOVOX_ERGT_HOME` | `blocked` | The private ERGT team; the current readers read kinship text only | `v3.py check --reader real` gives a labelled reading | [ReaderPort](specifications/reader-port.md) |
| T29 | B13 to B20 | `blocked` | A source that names them | Each block mapped by its real title | [Design 3.0](V3.md) |

## Owner decisions

| ID | Decision | State | Prepared material |
|---|---|---|---|
| T30 | Merge PR #29, then the design 3.0 review branch, into `main` | `owner` | [Migration record](MIGRATION.md#integrating-parallel-branches-into-design-30) |
| T31 | Publication, release, collaborators, licensing, media | `owner` | [Status](STATUS.md#decisions-that-stay-with-the-project-owner) |
