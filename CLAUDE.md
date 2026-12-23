# NovoXpertAGI: notes for coding agents

NovoXpertAGI is an open, volunteer-driven research project. Start with [README.md](README.md), [CONTRIBUTING.md](CONTRIBUTING.md) and the [architecture](docs/architecture/README.md).

**Current progress and the next unmet gates are in [docs/STATUS.md](docs/STATUS.md).** New contributors begin with [docs/CONTRIBUTOR_ONE.md](docs/CONTRIBUTOR_ONE.md). Update the status page in the same pull request as any milestone change. Every task, its state and what it waits for is on the [task board](docs/TASKS.md). Update its row in the same pull request.

## Start here for design 3.0

[Design 3.0](docs/DESIGN_3.md) is the canonical planning target. [V3.md](docs/V3.md) records which parts exist in code. The only active calendar is the proposed 90-day sequence in [ROADMAP.md](ROADMAP.md). The design keeps M0–M3, the editor and evaluation steps, and adds a reader boundary, a world journal sidecar and one rehearsal case.

- ERGT is private and stays outside this repository. Never copy ERGT code, checkpoints or NT3 data here. NT3 data is CLUTRR-derived and CC-BY-NC 4.0. Reach a local install only through `NOVOX_ERGT_HOME` and the [ReaderPort contract](docs/specifications/reader-port.md).
- A fixture reader result always says `provider: fixture`. Never relabel it as V3 or real. A missing real reader returns a status. Never fall back.
- Current private readers cover A3 and NT3 kinship text. Report the real reader as unavailable for code tasks.
- Keep lanes independent: follow the dependency table in [docs/COLLABORATION.md](docs/COLLABORATION.md), one lane per pull request.
- Write V3 records through `core/orchestration/world.py`. Leave the M1 journal and the editor reminder store as they are.

## Start here for the three-action VS Code pilot

For editor work, follow [the editor integration plan](docs/CLAUDE_VSCODE_PLAN.md). E1 passed on Windows, including the native Forget modal and the design 3.0 rehearsal command. macOS and Linux remain. Use it with the [reviewed component map](docs/architecture/VSCODE_REUSE.md). Run the Node adapter checks in addition to the seven offline suites. The editor preview runs alongside the core milestones. Its SQLite store holds personal reminders only. Keep the untrusted workspace gate, confirm writes and never infer that a static review proves behavior.

## Start here for graph-driven orchestration

Read the [engineering plan](docs/ORCHESTRATION_PLAN.md) first for implementation order and the [migration record](docs/MIGRATION.md) for scope. Check the [source map](docs/architecture/SOURCE_MAP.md) before considering external code. The skill-transfer roadmap is the evaluation companion. Check current code and tests before selecting the first unmet acceptance condition. M0 to M3 and evaluation step 2 are done. M4 is next and starts with a reviewed design proposal.

1. Inspect `git status --short --branch`, `git log -1 --oneline` and `git worktree list`. Preserve existing work. Work on a review branch.
2. Run both checks below and the seven suites. Compare the dictionary case and the two roles for `042`.
3. Keep the owner in control of the goal, budget, permissions and any export. Derive a local route from missing conditions and approved capabilities. Check a single effect and refresh the view. Never grant rights through a graph edge.
4. Make one reviewable change per milestone. Record affected files, commands, failures, skipped checks and the next unblocker. Do not publish, connect a model, retrieve executable packages or send data on the strength of this document.

```sh
python -B scripts/orchestration_demo.py --check
python -B scripts/orchestration_demo.py --planner fixed --check
```

## Project rules

- English is the only language of the repository: documentation, code comments, identifiers, commit messages, issues and pull requests.
- Test data in other scripts (for example Persian or Arabic-Indic digits) is written as `\uXXXX` escapes in Python and JSON source, never as raw characters.
- Every documentation link must resolve. Run `python -B scripts/check.py` before proposing a change. It checks links and runs all seven test suites offline.
- Keep the default experiments offline and standard-library-only. Optional interoperability checks use separately reviewed local sources outside the core. Use invented data. Never commit personal data, credentials or private project files.
- Commit author identity is `NovoXpertAGI contributors <contributors@novoxpertagi.invalid>` unless a contributor chooses to be credited by name.
- Distinguish a proposal, a local demonstration and a measured result. Report negative results and losses next to gains.

## Current research direction

For the skill-transfer study, follow the [evaluation roadmap](docs/CLAUDE_ROADMAP.md) and the [source and license review](docs/INTEGRATION_REVIEW.md). Follow the first unfinished dependency, check existing worktrees and preserve frozen evidence. Keep third-party formats outside the MIT core. The [paired availability audit](research/experiments/skill-transfer/skill-effect-audit/README.md) runs offline. [Optional format probes](scripts/interop/README.md) have separate dependencies.

[docs/STRATEGY.md](docs/STRATEGY.md) is an independent review with **proposed** status. It grants no authority to publish, change policy or run external jobs. Read it before working on skill transfer or evaluation.

The central open question is whether a node can learn when to use a shared skill, reserve local search time or ask for more evidence. Keep fixed-budget comparisons separate from extra-budget diagnostics, and report results per task family.

Reproduce the frozen strategy replay offline with Python 3.10+:

```sh
python -B research/experiments/skill-transfer/lab/strategy_replay.py --check
python -B research/experiments/skill-transfer/skill-effect-audit/skill_effect_audit.py --check
python -B research/experiments/skill-transfer/lab/mixed_replay.py --check
python -B scripts/check.py
```
