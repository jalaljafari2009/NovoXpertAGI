# Task board: what is done and what you can take

[Status](STATUS.md) · [Collaboration guide](COLLABORATION.md) · [First contributor](CONTRIBUTOR_ONE.md) · [Design 3.0](V3.md) · [Migration record](MIGRATION.md)

**Start here.** This is the single list of project work. Every task has a stable ID, a state, what it waits for and a check that says when it is done. Anyone, anywhere, can ask for a `ready` task and finish it alone with one checkout, offline, on invented data. **The project owner assigns each task before work starts.** The [status page](STATUS.md) keeps the evidence and history behind each row. The [collaboration guide](COLLABORATION.md) explains lanes, contracts and the task fields.

[test_task_board.py](../tests/reproducibility/test_task_board.py) checks this page: IDs are unique, states are known, every `done` row links its evidence and every `ready` row has a done-when check.

## How to take a task

1. Check this page and the open pull requests for the task ID. If a draft pull request already names it, join that pull request instead of starting a second implementation.
2. Ask for it in an issue whose title starts with the task ID, for example `T07: family-level intervals`. The project owner assigns the issue to you. That assignment is the go-ahead. It coordinates work and is not ownership. An assignment with no update for 14 days is open again.
3. Work on a topic branch from the latest `main`. Change one lane, through its contract. Run `python -B scripts/check.py` and the task's own check.
4. In the pull request, fill the [task fields](COLLABORATION.md#tracking-a-task-proposed): what changed, the exact commands, what failed, what you skipped and the next step. Change this row's state to `in review` in the same pull request.
5. A different person reviews, and only the project owner merges into `main`. Only a maintainer marks a row `done`, after checking the landed change, and moves your evidence link into it. If you stop, write the last passing revision and the next action in the pull request. Your credit stays.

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
| T06 | Press the progress Cancel button of the V3 rehearsal in a real host | `done` | | A slowed worker is cancelled from the notification and no draft opens. Met on Windows; the longer test phase passed 8 of 12 runs | [E1 records](CLAUDE_VSCODE_PLAN.md#e1--first-review-prove-the-installed-experience), [host_e1](../tests/editor/host_e1.cjs) |
| T17 | E2 preparation: a volunteer instruction page and an opt-in coarse-count sheet | `done` | | Two documents in a pull request; nobody is contacted | [Volunteer guide](E2_VOLUNTEER_GUIDE.md), [count sheet](E2_COUNT_SHEET.md) |
| T18 | E2 pilot with 12 volunteers | `owner` | T17 | The owner recruits and records consent | [Status](STATUS.md#blocked-now-and-why) |
| T19 | E3 and E4: wider release, Marketplace, signing | `blocked` | T18 shows a reason | Owner decisions recorded | [Status](STATUS.md#decisions-that-stay-with-the-project-owner) |
| T51 | Make the project easy to find: the citation, a small website, the text for a DOI and a list of places that could link to us | `in review` | | Part 1: `CITATION.cff` names the current article. The website, the text for a DOI and the list follow, each in its own pull request | [Issue #70](https://github.com/jalaljafari2009/NovoXpertAGI/issues/70), [citation](../CITATION.cff) |
| T59 | Forget leaves no text of an erased reminder in the store file | `in review` | T02 | `python -B -m unittest discover -s tests/integration -p test_editor_worker.py` and `node --test tests/editor/actions.test.cjs`. A store from an older version is cleaned at the next Forget. If the text may still be there, the person hears it and does not read "cleared" | [Erasing reminders](../applications/vscode/README.md#erasing-reminders) |
| T60 | The editor says what really happened, and its tests run by themselves | `in review` | T59 | `node --test tests/editor/actions.test.cjs` and `python -B -m unittest discover -s tests/integration -p test_editor_worker.py`. A check works after a save was ended by force, and a change during a save does not hide that it was saved. Every pull request runs the editor tests on two systems, and all suites once on Python 3.10 | [Checks](../.github/workflows/checks.yml), [editor plan](CLAUDE_VSCODE_PLAN.md#2-protocol-and-user-decisions) |

## Evaluation and research

| ID | Task | State | Needs first | Done when | Links |
|---|---|---|---|---|---|
| T07 | Evaluation step 1: frozen development protocol and manifest | `done` | | `python -B research/benchmarks/skill-transfer-v1/generate.py --check` | [Protocol](../research/benchmarks/skill-transfer-v1/protocol.md) |
| T08 | Evaluation step 2: mixed replay at equal budget, by its PR #29 author | `done` | | `python -B research/experiments/skill-transfer/lab/mixed_replay.py --check` | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md), [PR #29](https://github.com/jalaljafari2009/NovoXpertAGI/pull/29) |
| T09 | Second reviewer reruns the step 2 replay on a clean checkout | `ready` | A person other than the author | Byte-identical `--check` and a short report of command, revision and result | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md), [automated rerun, not a substitute](../research/reproductions/2026-12-24-b1f1003-t09-t22.md) |
| T10 | Step 3: family-level paired intervals with a cluster bootstrap | `done` | | A script with `--check` and a test; one interval per policy and cap on the wrapped suite, counts per family | [Intervals](../research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md), [Issue #6](https://github.com/jalaljafari2009/NovoXpertAGI/issues/6) |
| T32 | Step 3, second part: intervals for the five frozen mixes, including unrelated tasks | `ready` | | A script with `--check` and a test; the text says how nested mixes and few clusters limit the intervals | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md) |
| T11 | Three independent task families | `reserved` | Someone who did not design the policies | Families committed with sealed digests and a manifest test | [Issue #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9) |
| T12 | M4 design proposal, documents only | `in review` | | The owner approves the proposal | [Proposed reuse policy](specifications/reuse-policy.md) |
| T13 | M4 policy table on development data | `waiting` | T12 approved, then T32 | Tests for reuse, investigate and abstain | [Roadmap](CLAUDE_ROADMAP.md) |
| T14 | M5 exchange proposal: claim format and privacy tests | `in review` | | The owner approves the proposal | [Proposed claim format](specifications/exchange-claim.md) |
| T15 | M5 exchange between simulated owners | `waiting` | T14 approved | Withdrawal and replay tests pass with no transport | [Exchange](../core/orchestration/exchange.py) |
| T16 | M6 harness checks with the study labelled pending; M7 | `blocked` | T11, T13, T15 | Harness tests only; no held-out claim | [Roadmap](CLAUDE_ROADMAP.md) |
| T20 | Design 3.0 100-record audit | `blocked` | A source the owner permits, a second labeller, 20 controls | 100 records labelled twice with agreement reported | [V3 study](../research/benchmarks/v3-transfer-v1/protocol.md) |
| T21 | A software reader that reads code through the ReaderPort JSON contract, in any language | `done` | | Its responses validate against the contract and it reports `unavailable` honestly | [ReaderPort](specifications/reader-port.md), [test_ast_reader.py](../tests/unit/test_ast_reader.py) |
| T22 | Reproduce one public case of the papers on a clean checkout | `done` | | Command, revision, limitation and any failure recorded | [Rerun record](../research/reproductions/2026-12-24-b1f1003-t09-t22.md) |

## Design 3.0 lanes

Each lane already has a rehearsal on invented data. The next useful step is a new failure case with its test, or a second reviewer. See the [twelve routes](COLLABORATION.md#twelve-contribution-routes-proposed).

| ID | Task | State | Needs first | Done when | Links |
|---|---|---|---|---|---|
| T23 | Reader boundary, world journal, exchange, learning and service rehearsal | `done` | | `python -B applications/cli/v3.py status` and the seven suites | [Design 3.0](V3.md) |
| T24 | Causality: hold the rule fixed and change one binding, then the converse | `done` | | A test records changed and unchanged decisions | [test_causality.py](../tests/integration/test_causality.py) |
| T25 | Agents: revoke authority after planning, zero dispatches, reject a late reply | `done` | | A failing-then-passing test in the service suite | [test_v3_service.py](../tests/integration/test_v3_service.py) |
| T26 | Network: withdrawal delivered before its lesson, stale replay after restart | `done` | | A new case in the exchange tests | [test_exchange.py](../tests/integration/test_exchange.py) |
| T27 | Privacy: changing bytes or destination voids export approval, in the editor handoff too | `done` | | A test per route | [test_export_approval.py](../tests/privacy/test_export_approval.py), [actions.test.cjs](../tests/editor/actions.test.cjs) |
| T33 | Code-reading admission, data-only lessons, value-flow reader, and the commands `read`, `confirm`, `teach`, `ask` and `withdraw` | `done` | | The seven suites pass, and `python -B scripts/flow_check.py --functions 2000 --seed 1 --strict` on CPython 3.13 | [Evidence and flow](specifications/evidence-and-flow.md), [ReaderPort](specifications/reader-port.md#confirm-teach-ask-and-withdraw) |
| T34 | Withdrawal by origin in the world journal: a source takes its copies and the rules that rest on them with it | `done` | | `python -B -m unittest discover -s tests/integration -p test_world_roots.py` | [Withdrawal by origin](specifications/evidence-and-flow.md#withdrawal-by-origin) |
| T35 | Bind the records of `confirm` and `teach` to their origins, so that `withdraw` uses T34 | `done` | | `python -B -m unittest discover -s tests/integration -p test_command_origins.py` | [Withdraw a story](specifications/reader-port.md#withdraw-a-story-or-a-reference) |
| T44 | Withdrawal in the world journal names its caller: only the supplier of a source or the local owner may withdraw it | `done` | T34 | `python -B -m unittest discover -s tests/integration -p test_withdrawal_authority.py`. What was made from a source falls when all its suppliers took it back or replaced it | [Who may withdraw](specifications/evidence-and-flow.md#who-may-withdraw) |
| T28 | A real ERGT reader behind `NOVOX_ERGT_HOME` | `blocked` | Work in the [ERGT repository](https://github.com/jalaljafari2009/ERGT); the current readers read kinship and A3 text only | `v3.py read kinship_text` gives a stored reading with its version and profile | [ReaderPort](specifications/reader-port.md) |
| T29 | B13 to B20 | `blocked` | A source that names them | Each block mapped by its real title | [Design 3.0](V3.md) |

## Bringing the brain research into the application

Each row connects one tested result. The [research-to-product page](RESEARCH_TO_PRODUCT.md) gives the study, its limits and the rules for such a change.

| ID | Task | State | Needs first | Done when | Links |
|---|---|---|---|---|---|
| T36 | A command that drafts the missing question: the missing rule, rival results and a stored story that could settle it | `done` | | A test through the command line; the draft names no answer, and a plain frequency choice is reported beside it. `python -B -m unittest discover -s tests/integration -p test_draft_command.py` | [Draft the missing question](specifications/reader-port.md#draft-the-missing-question), [composition.py](../core/orchestration/composition.py), [LEARN02-B](../research/records/learn02b/README.md) |
| T37 | A rule taught on one origin is marked provisional. A second independent origin confirms it | `done` | T35 | `python -B -m unittest discover -s tests/integration -p test_provisional_rules.py`. A renamed copy does not count as the second origin, a false single reply cannot confirm a rule, and withdrawing one origin makes it provisional again | [Provisional and confirmed](specifications/reader-port.md#provisional-and-confirmed), [Brain 01.4](../research/records/brain-01.4/README.md), [origins](specifications/evidence-and-flow.md#withdrawal-by-origin) |
| T38 | A `challenge` command: hold a rule under doubt, store a refutation and keep the old version | `done` | T37 | `python -B -m unittest discover -s tests/integration -p test_challenge.py`. The case where one false checker answers everything is in the test and overwrites nothing | [Challenge a rule](specifications/reader-port.md#challenge-a-rule), [Brain 01.6](../research/records/brain-01.6/README.md), [Brain 01.9](../research/records/brain-01.9/README.md) |
| T39 | The planner uses the stored graph: answer, ask, or stop with a reason | `done` | T36 | One goal runs over several restarts within its budget, and a withdrawal in between changes the plan. `python -B -m unittest discover -s tests/integration -p test_pursue.py` | [Follow one goal](specifications/reader-port.md#follow-one-goal), [Orchestration](../core/orchestration/README.md) |
| T40 | A starting package of rules with origins, limits and counterexamples | `in review` | T37, T38 | `python -B -m unittest discover -s tests/integration -p test_install.py`. It installs offline, every rule can be withdrawn, installing never confirms a received rule, and `python -B research/benchmarks/family-rules-1/effect.py --check` measures it against an empty journal | [Install a package of rules](specifications/reader-port.md#install-a-package-of-rules), [how it was checked](../research/benchmarks/family-rules-1/README.md) |
| T45 | Port the Scale index to the current `main`, so that a question no longer reads every record | `ready` | | The patch works with the rule states of T37: its own tests and the seven suites pass, and answers with and without the index are equal, also after a withdrawal and a restart | [Patch against `bfa2da7`](../research/records/parallel-01/code/scale/scale-01.patch.txt), [Scale report](../research/records/parallel-01/freeze/scale/REPORT.md) |
| T46 | Deferred updates for hub sources: commit at once, mark the dependent answers, derive them in small steps | `waiting` | T45 | No marked answer is served, also after a crash between the steps, and the time of the change and of the whole catch-up are both reported | [Exploratory result](../research/records/parallel-01/freeze/scale/REPORT.md), [Parallel-01](../research/records/parallel-01/README.md) |
| T47 | A withdrawn source does not come back under another name: a copy with a new origin is on hold until the owner releases it | `done` | T44 | `python -B -m unittest discover -s tests/integration -p test_copies_on_hold.py`. The copy revives no answer in any order, a true second origin still counts, and a participant cannot silence the owner. `ask` says when a release would be enough for an answer, and never releases. A reworded copy stays undetected | [Copies on hold](specifications/evidence-and-flow.md#copies-on-hold), [Parallel-01](../research/records/parallel-01/README.md) |
| T48 | Two people share a rule through a file and can take it back | `in review` | T44, T47 | `python -B -m unittest discover -s tests/integration -p test_shared_rule.py`. A received rule is provisional, names its sender and needs a check of the receiver's own to be confirmed. No file and no takeback changes an answer that rests on the receiver's own evidence. Two people on two computers have not tried it yet | [Share one rule](specifications/shared-rule.md) |
| T49 | Compare two separate checkers: do they make the same mistakes? | `blocked` | The second checker, written separately in issue 25 | **The program is done:** it finds every deliberate mistake that changes an answer, a broken checker stops nothing, and the plan is frozen. `python -B -m unittest discover -s tests/reproducibility -p test_compare_checkers.py`. **The comparison waits for the second checker.** It is done when two people have decided its cases and the report is stored | [Frozen plan and use](../research/checkers/compare/README.md) |
| T52 | `ask` names every waiting copy, says when a longer path was not looked at, shows a doubt beside an answer from a file, and suggests the smallest set of sources to release or nothing | `in review` | T48 | `python -B -m unittest discover -s tests/integration -p test_what_ask_says.py`. The same messages give the same output in every order. The limit of four links stays | [ReaderPort](specifications/reader-port.md#confirm-teach-ask-and-withdraw), [Share one rule](specifications/shared-rule.md#what-a-received-rule-may-do) |
| T53 | What was made from a record that was taken back is on hold with a reason, and what comes after the owner withdrew its name changes nothing | `in review` | T52 | `python -B -m unittest discover -s tests/integration -p test_made_from_taken_back.py`. Every order gives the same state, nothing is deleted, and a record counts again while another one that stands says the same | [Made from a record that was taken back](specifications/evidence-and-flow.md#made-from-a-record-that-was-taken-back) |
| T54 | Two contents under one record name are disputed whatever came first, also if both came before their source | `in review` | T53 | `python -B -m unittest discover -s tests/integration -p test_two_contents.py`. Every order gives the same state, also with three contents, with one content twice, after a restart and when the source comes through `receive` | [Withdrawal by origin](specifications/evidence-and-flow.md#withdrawal-by-origin) |
| T55 | What is disputed supports nothing, and what was made from it waits with a reason until the dispute is over | `in review` | T57 | `python -B -m unittest discover -s tests/integration -p test_contradictions.py`. Every order gives the same state, every way in which a dispute ends has a test, in chains of up to 32 records too, and `ask` names who supplied each content | [Contents that contradict each other](specifications/evidence-and-flow.md#contents-that-contradict-each-other) |
| T56 | One number in a shared file stands for one teaching | `done` | T48 | `python -B -m unittest discover -s tests/integration -p test_one_number.py`. A corrected rule gets a new number, a number that came for two teachings is not passed on, and a takeback ends exactly one rule | [One number, one teaching](specifications/shared-rule.md#one-number-one-teaching) |
| T57 | Every participant has a store of their own: the journal refuses a record under the name of somebody else, and two store names are never mixed up | `in review` | T54 | `python -B -m unittest discover -s tests/integration -p test_own_store.py`. A journal from before is read as it was, and its withdrawals still hold | [Who may withdraw](specifications/evidence-and-flow.md#who-may-withdraw) |
| T58 | The pages and the program say the same in four places: what came before a call in the evidence, a frame that does not fit a lesson, another result beside a rule that is shared, and the name of a withdrawn story | `in review` | T55 | `python -B -m unittest discover -s tests/integration -p test_command_origins.py`, the same with `test_shared_rule.py`, and `python -B -m unittest discover -s tests/unit -p test_profile.py`. A shared file is the same with and without another result beside the rule, and a story that never existed stays `unknown_story` | [Evidence and flow](specifications/evidence-and-flow.md#status-of-a-reading), [Share one rule](specifications/shared-rule.md), [Withdraw a story](specifications/reader-port.md#withdraw-a-story-or-a-reference) |
| T61 | `ask` and `pursue` name beside the answer a rule under doubt that would turn it into a conflict | `in review` | T58 | `python -B -m unittest discover -s tests/integration -p test_doubt_beside_answer.py`. The answer, the status and the exit code stay. On random small graphs every challenge is really withdrawn: the answer becomes a conflict exactly for the rules that the field names | [Challenge a rule](specifications/reader-port.md#which-status-wins) |
| T62 | A journal with many names that have several contents is read once, and not once for every name | `in review` | T55 | `python -B -m unittest discover -s tests/integration -p test_contradictions.py`. A test counts the steps of the database: four times as many names cost about four times as much | [Contents that contradict each other](specifications/evidence-and-flow.md#contents-that-contradict-each-other) |
| T65 | Two people compare a shared file in a call: 30 digits of its exact bytes, which `receive` can also check | `in review` | T48 | `python -B -m unittest discover -s tests/integration -p test_file_digits.py`. A file with other digits stores nothing. No two people have tried it yet | [Compare by voice](specifications/shared-rule.md#compare-by-voice) |

## Owner decisions

| ID | Decision | State | Prepared material |
|---|---|---|---|
| T30 | Merge PR #29, then the design 3.0 review branch, into `main`. Both landed on 24 December 2026, in merges `97eab65` (PR #29) and `0624372` (PR #30) | `done` | [Migration record](MIGRATION.md#integrating-parallel-branches-into-design-30) |
| T31 | Publication, release, collaborators, licensing, media | `owner` | [Status](STATUS.md#decisions-that-stay-with-the-project-owner) |
