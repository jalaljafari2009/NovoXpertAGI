# Project status and handoff

[Contributor start](CONTRIBUTOR_ONE.md) · [Engineering plan](ORCHESTRATION_PLAN.md) · [Editor plan](CLAUDE_VSCODE_PLAN.md) · [Evaluation roadmap](CLAUDE_ROADMAP.md) · [Agent notes](../CLAUDE.md)

**Snapshot of 22 December 2026.** This page records what is finished, what was measured, what is still unproven and what comes next, in dependency order. Update it in the same pull request whenever a milestone or gate changes. Everything below runs offline on invented data.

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
| | E1 on macOS and Linux, native Forget modal by hand | Open | | |
| | E2 · pilot with 12 volunteers | Open, needs people | | |
| | E3 and E4 | Not started | | E3 only if E2 justifies it |
| [Evaluation](CLAUDE_ROADMAP.md) | Step 1 · frozen development protocol and manifest | Local part done | `c274b5d` | [protocol](../research/benchmarks/skill-transfer-v1/protocol.md), 5 tests |
| | Step 1 · three independent families | Open, needs a different designer | | [Issue #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9) |
| | Step 2 · mixed-workload, equal-budget baselines | Done on development data, in review. Merge waits for the owner | `23c90e4` on `research/mixed-replay-step2`, [PR #29](https://github.com/jalaljafari2009/NovoXpertAGI/pull/29) | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md), 10 tests, [issue #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2) |
| | Step 3 · durable records | Covered by the M1 journal for execution. A claim projection waits for M5 | | |
| | Steps 4 to 9 | Not started | | |

The integration merge `71736e5` joins the core milestones and the editor. Both started from `d487457`, merged without conflicts, and keep the editor's reminder store separate from the M1 journal.

## Measured so far (development evidence only)

| Finding | Number | Limit |
|---|---|---|
| A replayed objection after a real process restart | A second identifier costs 4 action units instead of 6. A quantity keeps its 3-unit path. Another owner, a new store and a revised verifier stay at 6 | Ten hand-designed cases. Units are declared action costs, not tokens or time |
| Checked deduplication patch | Two rules are rejected for losing an intention, the third is verified at 11 units. With the journal, the next task costs 5 | Three candidates and five invented cases |
| Full view rebuild | About 17 ms for 10,000 observations and 200 skills. Search takes about 100 ms on the same input | One Windows host, synthetic chain |
| Shared library on 364 tasks at 1,500 operations | 85 solutions gained, 31 lost against personal | [Strategy replay](../research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md). Grouping was examined after the experiment |
| One shared skill | Enabled 11 solutions and displaced 17 | [Paired audit](../research/experiments/skill-transfer/skill-effect-audit/README.md) |
| Five frozen mixes of 120 tasks at equal budget | At 600 operations `personal` wins at 0% related (14 against 7 for `shared_6`) and 25% (13 against 11). `shared_6` wins from 50% (17 against 10) to 100% (21 against 3). The fixed probe wins at no mix. At 1,500, `shared_6` loses 18 to 22 personal solutions in every mix | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md). Development families by the policy designers, nested mixes, no intervals |
| Editor on VS Code 1.145.2 for Windows | The supplied VSIX did nothing. The rebuilt one passed the whole E1 matrix from the checkout and as an installed VSIX | One machine |

**Not established.** No independent evaluation exists. There is no measurement of token or money savings, no user adoption result, no production sandbox, no claim of general intelligence and no evidence that the graph beats a simpler control. macOS and Linux desktops are untested.

## Work queue

The queue holds the steps that one contributor can run now on a Windows host with no macOS or Linux desktop. Steps run one at a time, each after the contributor approves it. Update this section when a step finishes.

### Progress

| # | Step | State | Where | Notes |
|---:|---|---|---|---|
| 1 | Submit evaluation step 2 for review | **Done**. Merge waits for the owner | [PR #29](https://github.com/jalaljafari2009/NovoXpertAGI/pull/29), [comment on issue #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2#issuecomment-7949899655) | `check.py` passes 156 tests and 705 links. The 5 Node tests pass on Node 24.24.0 |
| 2 | Finish E1 on Windows. Build the VSIX, rerun the [host_e1](../tests/editor/host_e1.cjs) phases on VS Code 1.146.0, answer the native Forget modal by hand twice | Not started | | Needs a person at the desktop for the two modal answers |
| 3 | Family-level paired intervals with a cluster bootstrap | Not started | [Issue #6](https://github.com/jalaljafari2009/NovoXpertAGI/issues/6) | Gives M4 an honest estimate of the rule to beat |
| 4 | M4 design proposal, task C in the [contributor guide](CONTRIBUTOR_ONE.md) | Not started | | Documents only. The owner reviews it |
| 5 | M4 policy table on development data | Not started | | Waits for an approved step 4 |
| 6 | M5 exchange proposal: claim format and privacy tests | Not started | | Documents only. The owner reviews it |
| 7 | M5 exchange between simulated owners | Not started | | Waits for an approved step 6. No transport is enabled |
| 8 | M6 synthetic harness checks, with the study labeled pending | Not started | | Depends on steps 5 and 7 |
| — | E2 preparation documents (optional) | Not started | | For the owner: a volunteer instruction page for testing one change of their choice and an opt-in coarse-count sheet. Nobody is contacted |

**Partial so far:** none in this queue. Outside it, E1 is done on Windows except the native Forget modal, and evaluation step 1 is done locally but lacks independent families.

### Execution order

Run step 2 next, then steps 3 to 8 in order. The order follows the dependencies:

- Step 3 comes before step 4 because the proposal must say which fixed rule M4 has to beat and how uncertain that estimate is. At 600 operations the rule is `personal` at 0% and 25% related and `shared_6` from 50% upward.
- Steps 5 and 7 each wait for owner approval of the proposal before them.
- Step 8 needs M4 and M5. It can check the harness, but it cannot report a held-out result.

Step 2 is independent of steps 3 to 8, so it can move later if no one can answer the modal.

### Blocked now and why

| Item | Limitation |
|---|---|
| E1 on macOS and Linux | No macOS or Linux desktop is available. The current host is a Windows virtual machine without administrator rights or nested virtualization, so it cannot run WSL2, Docker or a Linux virtual machine |
| E2 pilot | The owner must recruit and consent 12 volunteers. Contributors support with fixes, never with collected code or transcripts |
| E3 and E4 | E3 starts only if E2 justifies it. E4 needs owner decisions on Marketplace listing, signing and release |
| Three independent families ([issue #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9)) | Needs a designer who did not write the policies. No volunteer has taken the issue yet |
| Evaluation split, held-out M6 comparison, roadmap steps 7 to 9 and M7 | All need sealed independent families |
| Model track and real-task pilot | Needs model access authorized by the owner, volunteer teams and an isolated environment |
| Merging PR #29 and closing issue #2 | The owner's decision |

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
git diff --check
```

At this snapshot the run gives 156 Python tests in seven suites, 5 Node tests and about 700 resolved local links. The VSIX is not stored in the repository. Build it with a locally reviewed `@vscode/vsce` 4.1.1 as the editor plan describes.
