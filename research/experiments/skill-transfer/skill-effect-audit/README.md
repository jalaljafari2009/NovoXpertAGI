# What changes when one skill is available?

[Engineering review](../../../../docs/INTEGRATION_REVIEW.md) · [Previous replay](../lab/STRATEGY_REPLAY.md) · [Source](skill_effect_audit.py) · [Lab license](../LICENSE)

The solver searches for a short program that fits visible text examples. Adding a familiar three-operation sequence as one search edge can help a solution appear earlier. It can also exhaust the search budget before the solver finds a different solution. We measure both effects by removing each of six edges separately and keeping the other five in order. The primitive operations remain available, and a triple still costs three operations.

## Reproduce from the repository root

Use Python 3.10 or later with assertions enabled. The reference run used Python 3.12. The audit uses the standard library and the sibling [lab](../lab/README.md). No network, model, accounts, optional adapters or external datasets are required.

```sh
python -B research/experiments/skill-transfer/skill-effect-audit/skill_effect_audit.py --check
```

The script first checks the full-library status and operation count of each case at the current budget against [the original trials](../lab/strategy_results/trials.csv). It compares the three regenerated files with the frozen copies byte for byte in a temporary directory. A discrepancy returns a nonzero exit code. Inspect any input mismatch before considering a new version of the fixtures. Never tune a policy against these outcomes and describe them as unseen.

For a separate copy, select a new or empty output directory. The optional `--lab PATH` loads local Python modules and should only point to a reviewed checkout.

```sh
python -B research/experiments/skill-transfer/skill-effect-audit/skill_effect_audit.py --out private/audit-run
```

## Read the evidence

| File | Unit | Interpretation |
|---|---|---|
| [inputs.json](results/inputs.json) | Five SHA-256 digests | Four lab sources and the original task-level reference at [d3a8e67](https://github.com/jalaljafari2009/NovoXpertAGI/tree/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b). |
| [paired.csv](results/paired.csv) | 5,160 rows | 430 tasks × 2 budgets × 6 omissions. Group by `suite`, `group`, `task`, `budget` and `macro`. Compare `full` with `without`. Operations are charged separately in each arm. |
| [effects.csv](results/effects.csv) | 24 rows | Two suites × 2 budgets × 6 omissions. `also_personal=1` identifies the single macro available to the personal library. |

A **pass** satisfies the visible and additional examples. A **hidden failure** passes visible examples and fails at least one additional check. An **abstention** means search returned no answer. A gain is an assignment solved only with the macro available. A loss is an assignment solved only without it. Net effect equals gains minus losses. The six omissions reuse the same full-library arm. Their effects cannot be added, and the 5,160 comparisons are statistically dependent.

In the 364 wrapped tasks at 600 operations, with `normalize casefold strip_edges` available, the solver gained tasks 23 and 287 and lost 66 and 298. Both arms solved 42 tasks. Removing the macro reduced hidden failures from 21 to 15 while returning six fewer answers overall. At 1,500 operations the same macro gained 11 solves and displaced 17. These are observations about the search order on public synthetic tasks. They do not measure model use or establish whether another project performs better.

The [format probes](../../../../scripts/interop/README.md) address a separate question about importing a skill as data. They have optional dependencies and are outside the offline test suite.
