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
| | Step 2 · mixed-workload, equal-budget baselines | Done on development data, in review | `research/mixed-replay-step2` | [Mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md), 10 tests, [issue #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2) |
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

## Next work in dependency order

1. **E1 completion.** Answer the native Forget modal by hand on Windows, then run E1 on macOS and Linux. Record each run in the editor plan.
2. **Evaluation step 2. Done on development data, in review.** The [mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md) ran `personal`, `shared_6` and `probe` on the five frozen mixes at both caps, with a byte-identical `--check` replay.
3. **M4.** Start with the design proposal, task C in the [contributor guide](CONTRIBUTOR_ONE.md). Freeze the scope keys, update rule and accounting, then build the policy table described in the engineering plan. The rule to beat depends on the mix: `personal` at 0% and 25% related, `shared_6` from 50% upward at 600 operations. Keep the policy optional if it cannot beat the best fixed rule.
4. **Independent families.** A contributor who did not design the policies writes at least three families. Seal them before anyone runs a policy on them. This unlocks the evaluation split, M6 and steps 7 to 9.
5. **E2 pilot.** The owner recruits 12 volunteers. Contributors support with fixes, never with collected code or transcripts.
6. **M5, then M6 and M7.** Exchange only after a reviewed claim format and privacy tests.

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
