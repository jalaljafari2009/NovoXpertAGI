# Project status and handoff

[Contributor start](CONTRIBUTOR_ONE.md) · [Engineering plan](ORCHESTRATION_PLAN.md) · [Editor plan](CLAUDE_VSCODE_PLAN.md) · [Evaluation roadmap](CLAUDE_ROADMAP.md) · [Agent notes](../CLAUDE.md)

**Design 3.0 transition of 23 December 2026.** The canonical target is now [design 3.0](DESIGN_3.md), and [V3.md](V3.md) tracks what is built. The rehearsal slice and the reader boundary reached `main` on 24 December 2026 through PR #30 (merge `0624372`). The transition itself left the earlier rows unchanged.

**Task board.** Every open and finished task, with its state and what it waits for, is on the [task board](TASKS.md). Start there to see what you can take.

**State of 29 December 2026.** This page records what is finished, what was measured, what is still unproven and what comes next, in dependency order. Update it in the same pull request whenever a milestone or gate changes. Rows with an earlier date keep the result of that day.

## Research and application

| Area | State | Where |
|---|---|---|
| Brain studies 01.1 to 01.9, Parallel-01, LEARN01 to LEARN02-B, code readers, engine speed | Recorded with plans, code and results, failures included | [Records](../research/records/README.md), [what we learned](../research/FINDINGS.md) |
| Rows behind the brain studies | Published. A script recomputes the main numbers without a model or a network. Three large files of 01.9 are in a release. The package of Parallel-01 is in another | [Row data](../research/data/README.md), releases [01.9](https://github.com/jalaljafari2009/NovoXpertAGI/releases/tag/data-brain-01.9) and [Parallel-01](https://github.com/jalaljafari2009/NovoXpertAGI/releases/tag/data-parallel-01) |
| Article | Second edition, 31 December 2026, as PDF and source. The first edition stays beside it | [Distributed Collective Intelligence](../research/papers/distributed-collective-intelligence-2nd-edition.pdf) |
| Connection to the application | Partial. Memory, traceable answers and withdrawal by origin run. Learning, questions, repair and sharing are partly connected or missing | [From research to the application](RESEARCH_TO_PRODUCT.md) |
| Latest brain result | Parallel-01, all replies simulated: **no gain shown** for a planned pair of questions, **equivalence not shown** for shared lessons, two checkers feasibility only. Storage targets met at 100,000 records, except for hub changes. Deployment blocked | [Parallel-01](../research/records/parallel-01/README.md) |

## Where the three plans stand

| Plan | Item | State | Commit | Evidence |
|---|---|---|---|---|
| [Engineering](ORCHESTRATION_PLAN.md) | M0 · bounded planner, single-step dispatch, ten reference cases | Done | `d487457` | `scripts/orchestration_demo.py --check` for native and fixed |
| | M1 · private SQLite decision journal, replay after restart | Done | `faf3146` | [journal.py](../core/orchestration/journal.py), 16 tests, `--replay-demo` |
| | M2 · task view from observations, explanation of every choice | Done | `b916b09` | [projection.py](../core/orchestration/projection.py), 15 tests, rebuild profile |
| | M3 · checked patch preview for one local coding task | Done | `b785887` | [preview.py](../applications/cli/preview.py), [fixture.py](../adapters/test_runners/fixture.py), 12 tests |
| | M4 · learn when to reuse, investigate or abstain | **Next**. Step 2 is done, so the design proposal comes first | | |
| | M5 to M7 · exchange, graph comparison, deployment decision | Not started | | M6 needs independent families |
| [Editor](CLAUDE_VSCODE_PLAN.md) | Three-action VS Code preview | Done | `b819608` | 5 Node tests, worker and review tests |
| | E1 · real Extension Development Host | **Done on Windows**, two defects fixed | `8dfbdca` | [host_e1.cjs](../tests/editor/host_e1.cjs), record in the editor plan |
| | Native Forget modal, cancel and confirm | **Done on Windows**, 23 December 2026, answered through UI Automation outside test mode | | `forget` phase in [host_e1.cjs](../tests/editor/host_e1.cjs), record in the editor plan |
| | Progress Cancel button of the V3 rehearsal | **Met on Windows**, 24 December 2026, [T06](TASKS.md). The cancellation step passed in all 12 recorded runs, the whole phase in 8 | | `cancel` phase in [host_e1.cjs](../tests/editor/host_e1.cjs), record in the editor plan |
| | E1 on macOS and Linux | Open, [T04 and T05](TASKS.md) | | |
| | E2 · pilot with 12 volunteers | Open, needs people | | |
| | E3 and E4 | Not started | | E3 only if E2 justifies it |
| [Evaluation](CLAUDE_ROADMAP.md) | Step 1 · frozen development protocol and manifest | Local part done | `c274b5d` | [protocol](../research/benchmarks/skill-transfer-v1/protocol.md), 5 tests |
| | Step 1 · three independent families | Open, needs a different designer | | [Issue #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9) |
| | Step 2 · mixed-workload, equal-budget baselines | Done on development data, in `main` since 24 December 2026. A second reviewer's rerun is open ([T09](TASKS.md)) | `23c90e4`, merged by `97eab65` and `0624372`, [PR #29](https://github.com/jalaljafari2009/NovoXpertAGI/pull/29) | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md), 10 tests, [issue #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2) |
| | Step 3 · durable records | Covered by the M1 journal for execution. A claim projection waits for M5 | | |
| | Steps 4 to 9 | Not started | | |

The integration merge `71736e5` joins the core milestones and the editor. Both started from `d487457`, merged without conflicts, and keep the editor's reminder store separate from the M1 journal.

## Design 3.0 gates

| Gate | State | Evidence |
|---|---|---|
| Reader boundary (ReaderPort, `NOVOX_ERGT_HOME`) | Done, adapter side | [reader-port.md](specifications/reader-port.md), [test_reader.py](../tests/unit/test_reader.py) |
| Real ERGT reader for code | **Unavailable**. The engine is public in the [ERGT repository](https://github.com/jalaljafari2009/ERGT) since December 2026, without checkpoints. Its readers cover A3 and NT3 kinship text only. NT3 inference also needs PyTorch, absent on the migration host | The owner's local wrapper answers `unsupported_task` for code |
| Rehearsal: receipt case 800 / 900 / 883, relay, revocation, version sets | Done with the fixture provider | [test_v3_service.py](../tests/integration/test_v3_service.py) |
| World journal sidecar, shadow import, rollback drill | Done on invented data | [test_world.py](../tests/integration/test_world.py) |
| Withdrawal by origin | Done for invented data. `confirm` and `teach` bind what they store to the text of the story, and `withdraw --story` takes renamed copies and taught rules with it. A copy that arrives under a new origin is on hold until the owner releases it. A reworded copy is not recognized | [reader-port.md](specifications/reader-port.md#withdraw-a-story-or-a-reference), [test_world_roots.py](../tests/integration/test_world_roots.py), [test_command_origins.py](../tests/integration/test_command_origins.py), [test_copies_on_hold.py](../tests/integration/test_copies_on_hold.py) |
| Data-only exchange and withdrawal | Done in a local journal. No signatures or transport | [test_exchange.py](../tests/integration/test_exchange.py) |
| One rule shared between two journals through a file, and taken back | Done with invented data, in separate processes on one computer. **Open:** two people on two computers. No signature, no network | [shared-rule.md](specifications/shared-rule.md), [test_shared_rule.py](../tests/integration/test_shared_rule.py) |
| 100-record audit | **Open**. 0 reviewed, 100 missing | [V3 study](../research/benchmarks/v3-transfer-v1/protocol.md) |
| Export approval | **Defect fixed**. The approval digest covered the bytes but not the destination, so an approval could be relabelled. It now binds both, which changes the digest format: approvals made before the change are void | [test_export_approval.py](../tests/privacy/test_export_approval.py) |
| Causality, revocation, early withdrawal and stale replay | Done, invented data | [test_causality.py](../tests/integration/test_causality.py), [test_v3_service.py](../tests/integration/test_v3_service.py), [test_exchange.py](../tests/integration/test_exchange.py) |
| Non-learned AST baseline for code | Done. A separate program, never selected as the ERGT reader | [reader-port.md](specifications/reader-port.md#providers) |
| Evidence-gated readings, data-only lessons and the value-flow reader | Done, invented data. The reader bridge applies the admission to code readings. The service calls none of these modules. The readers are parsers, not ERGT | [evidence-and-flow.md](specifications/evidence-and-flow.md) |
| Commands on the stored graph: `read`, `confirm`, `teach`, `challenge`, `ask`, `draft`, `withdraw`, `release`, `share`, `receive` | Done, tested with a stub reader and invented stories. No ERGT inference runs in the tests | [reader-port.md](specifications/reader-port.md#confirm-teach-ask-and-withdraw), [test_graph_commands.py](../tests/integration/test_graph_commands.py), [test_real_read.py](../tests/integration/test_real_read.py) |
| Editor command for the V3 service | **Done in a real Windows host** from the checkout and the rebuilt VSIX: same outcomes as the CLI, fixture label, refused in restricted mode, no reminder writes. The notification's Cancel button was pressed in a real Windows host on 24 December, see T06 above. The full set of host phases predates the approval change above and has not been repeated | [actions.test.cjs](../tests/editor/actions.test.cjs), packaged-runtime test |

## Measured so far (development evidence only)

| Finding | Number | Limit |
|---|---|---|
| A replayed objection after a real process restart | A second identifier costs 4 action units instead of 6. A quantity keeps its 3-unit path. Another owner, a new store and a revised verifier stay at 6 | Ten hand-designed cases. Units are declared action costs, not tokens or time |
| Checked deduplication patch | Two rules are rejected for losing an intention, the third is verified at 11 units. With the journal, the next task costs 5 | Three candidates and five invented cases |
| Full view rebuild | About 17 ms for 10,000 observations and 200 skills. Search takes about 100 ms on the same input | One Windows host, synthetic chain |
| Shared library on 364 tasks at 1,500 operations | 85 solutions gained, 31 lost against personal | [Strategy replay](../research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md). Grouping was examined after the experiment |
| One shared skill | Enabled 11 solutions and displaced 17 | [Paired audit](../research/experiments/skill-transfer/skill-effect-audit/README.md) |
| The same 364 tasks, resampled by their six clusters | Pass-rate difference against personal, 95% interval. `shared_6`: +0.069 (−0.005 to +0.141) at 600 and +0.148 (−0.130 to +0.312) at 1,500. All four intervals include zero | [Strategy replay](../research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md). Six clusters make a percentile interval crude |
| Five frozen mixes of 120 tasks at equal budget | At 600 operations `personal` wins at 0% related (14 against 7 for `shared_6`) and 25% (13 against 11). `shared_6` wins from 50% (17 against 10) to 100% (21 against 3). The fixed probe wins at no mix. At 1,500, `shared_6` loses 18 to 22 personal solutions in every mix | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md). Development families by the policy designers, nested mixes, no intervals |
| Design 3.0 rehearsal worker, one request | Peak working set about 21.5 MiB, peak private memory about 14 MiB, about 0.5 s wall time including interpreter start, three runs | One Windows host, worker process only, fixture reader. Editor and total process memory not included. Says nothing about a real reader |
| Editor on VS Code 1.145.2 for Windows | The supplied VSIX did nothing. The rebuilt one passed the whole E1 matrix from the checkout and as an installed VSIX | One machine |
| Design 3.0 VSIX on VS Code 1.145.2 for Windows, 23 December 2026 | All seven E1 phases passed, including `v3` and the native Forget modal. One of four `first` runs failed at a clipboard paste; the other three passed | One machine. Modal answered by UI Automation, not a person |

**Not established.** No independent evaluation exists. There is no measurement of token or money savings, no user adoption result, no production sandbox, no claim of general intelligence and no evidence that the graph beats a simpler control. macOS and Linux desktops are untested.

## Work queue

The queue holds the steps that one contributor can run now on a Windows host with no macOS or Linux desktop. Steps run one at a time, each after the contributor approves it. Update this section when a step finishes.

### Progress

| # | Step | State | Where | Notes |
|---:|---|---|---|---|
| 1 | Submit evaluation step 2 for review | **Done**. In `main` since 24 December 2026 | [PR #29](https://github.com/jalaljafari2009/NovoXpertAGI/pull/29), [comment on issue #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2#issuecomment-7949899655) | `check.py` passes 156 tests and 705 links. The 5 Node tests pass on Node 24.24.0 |
| 2 | Finish E1 on Windows. Build the VSIX, rerun the [host_e1](../tests/editor/host_e1.cjs) phases on VS Code 1.146.0, answer the native Forget modal by hand twice | **Done on 1.145.2**, 23 December 2026 | [Editor plan](CLAUDE_VSCODE_PLAN.md) | 1.146.0 is not installed on this host. The modal was answered through UI Automation |
| 3 | Family-level paired intervals with a cluster bootstrap | Done ([T10](TASKS.md)) | [Issue #6](https://github.com/jalaljafari2009/NovoXpertAGI/issues/6) | Covers the wrapped suite only, where every task is related. The mixes, on which the rule M4 must beat is defined, still have no intervals ([T32](TASKS.md)) |
| 4 | M4 design proposal, task C in the [contributor guide](CONTRIBUTOR_ONE.md) | Drafted, waits for the owner | [Proposal](specifications/reuse-policy.md) | Documents only. The owner reviews it |
| 5 | M4 policy table on development data | Not started | | Waits for an approved step 4 |
| 6 | M5 exchange proposal: claim format and privacy tests | Drafted, waits for the owner | [Proposal](specifications/exchange-claim.md) | Documents only. The owner reviews it |
| 7 | M5 exchange between simulated owners | Not started | | Waits for an approved step 6. No transport is enabled |
| 8 | M6 synthetic harness checks, with the study labeled pending | Not started | | Depends on steps 5 and 7 |
| — | E2 preparation documents (optional) | Drafted, waits for the owner | [Guide](E2_VOLUNTEER_GUIDE.md), [sheet](E2_COUNT_SHEET.md) | For the owner: a volunteer instruction page for testing one change of their choice and an opt-in coarse-count sheet. Nobody is contacted |

**Partial so far:** none in this queue. Outside it, E1 is done on Windows including the native Forget modal, and evaluation step 1 is done locally but lacks independent families.

### Execution order

Step 2 is done on Windows. Run steps 3 to 8 in order. The [task board](TASKS.md) gives each step an ID and a state. The order follows the dependencies:

- Step 3 comes before step 4 because the proposal must say which fixed rule M4 has to beat and how uncertain that estimate is. At 600 operations the rule is `personal` at 0% and 25% related and `shared_6` from 50% upward.
- Steps 5 and 7 each wait for owner approval of the proposal before them.
- Step 8 needs M4 and M5. It can check the harness, but it cannot report a held-out result.


### Blocked now and why

| Item | Limitation |
|---|---|
| E1 on macOS and Linux ([T04, T05](TASKS.md)) | The owner has no macOS or Linux machine, so support is claimed for Windows only until a volunteer runs the phases. No macOS or Linux desktop is available. The current host is a Windows virtual machine without administrator rights or nested virtualization, so it cannot run WSL2, Docker or a Linux virtual machine |
| E2 pilot | The owner must recruit and consent 12 volunteers. Contributors support with fixes, never with collected code or transcripts |
| E3 and E4 | E3 starts only if E2 justifies it. E4 needs owner decisions on Marketplace listing, signing and release |
| Three independent families ([issue #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9)) | Needs a designer who did not write the policies. No volunteer has taken the issue yet |
| Evaluation split, held-out M6 comparison, roadmap steps 7 to 9 and M7 | All need sealed independent families |
| Model track and real-task pilot | Needs model access authorized by the owner, volunteer teams and an isolated environment |
| Design 3.0 100-record audit ([design 3.0](V3.md)) | Needs a permitted source, 20 independent controls and a second labeller. 0 of 100 reviewed |
| Closing issue #2 | The owner's decision. The work of PR #29 is in `main` |

## Decisions that stay with the project owner

Merging to `main`, adding collaborators, any publication or release, Marketplace listing and signing, contacting users, paid placements, licensing, the social preview image and the media kit. The press release in the media kit still quotes older numbers. A plan or this page grants none of these.

## Verify a checkout

Use Python 3.10+ with SQLite, Git and Node 22+. The full run takes about three minutes.

```sh
python -B scripts/check.py
node --test tests/editor/actions.test.cjs
python -B scripts/orchestration_demo.py --check
python -B scripts/orchestration_demo.py --planner fixed --check
python -B scripts/orchestration_demo.py --replay-demo
python -B research/experiments/skill-transfer/lab/strategy_replay.py --check
python -B research/experiments/skill-transfer/skill-effect-audit/skill_effect_audit.py --check
python -B research/benchmarks/skill-transfer-v1/generate.py --check
python -B research/experiments/skill-transfer/lab/mixed_replay.py --check
python -B applications/cli/v3.py status
git diff --check
```

At this snapshot the run gives 156 Python tests in seven suites, 5 Node tests and about 700 resolved local links. The VSIX is not stored in the repository. Build it with a locally reviewed `@vscode/vsce` 4.1.1 as the editor plan describes. With design 3.0 integrated the same run gives 242 Python tests in seven suites, 7 Node tests and 1229 resolved local links. On 28 December 2026 it gives 368 Python tests, 7 Node tests and about 1,690 links.
