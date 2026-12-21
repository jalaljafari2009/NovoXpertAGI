# NovoXpertAGI: notes for coding agents

NovoXpertAGI is an open, volunteer-driven research project. Start with [README.md](README.md), [CONTRIBUTING.md](CONTRIBUTING.md) and the [architecture](docs/architecture/README.md).

## Project rules

- English is the only language of the repository: documentation, code comments, identifiers, commit messages, issues and pull requests.
- Test data in other scripts (for example Persian or Arabic-Indic digits) is written as `\uXXXX` escapes in Python and JSON source, never as raw characters.
- Every documentation link must resolve. Run `python -B scripts/check.py` before proposing a change. It checks links and runs all seven test suites offline.
- Use only the standard library for experiments and keep them offline. Use invented data. Never commit personal data, credentials or private project files.
- Commit author identity is `NovoXpertAGI contributors <contributors@novoxpertagi.invalid>` unless a contributor chooses to be credited by name.
- Distinguish a proposal, a local demonstration and a measured result. Report negative results and losses next to gains.

## Current research direction

For skill integration, start with the [Claude execution roadmap](docs/CLAUDE_ROADMAP.md) and the [source and license review](docs/INTEGRATION_REVIEW.md). Follow the first unfinished dependency, check existing worktrees and preserve frozen evidence. Keep third-party formats outside the MIT core. The [paired availability audit](research/experiments/skill-transfer/skill-effect-audit/README.md) runs offline. [Optional format probes](scripts/interop/README.md) have separate dependencies.

[docs/STRATEGY.md](docs/STRATEGY.md) is an independent review with **proposed** status. It grants no authority to publish, change policy or run external jobs. Read it before working on skill transfer, evaluation or the 90-day plan.

The central open question is whether a node can learn when to use a shared skill, reserve local search time or ask for more evidence. Keep fixed-budget comparisons separate from extra-budget diagnostics, and report results per task family.

Reproduce the frozen strategy replay offline with Python 3.10+:

```sh
python -B research/experiments/skill-transfer/lab/strategy_replay.py --check
python -B research/experiments/skill-transfer/skill-effect-audit/skill_effect_audit.py --check
python -B scripts/check.py
```
