# NovoXpertAGI research context

The following independent review is a proposal for maintainers. It grants no authority to publish, change policy or run external jobs.

@docs/STRATEGY.md

The central question for the next experiment is whether a node can learn when to use a shared skill, reserve local search time or ask for more evidence. Keep the fixed-budget comparison separate from the extra-budget diagnostic.

From the repository root, reproduce the frozen data offline with Python 3.10+.

```sh
python -B research/experiments/skill-transfer/lab/strategy_replay.py --check
python -B scripts/check.py
```
