# Independence pilot

[Research](../../RESEARCH.md) · [Roadmap](../../ROADMAP.md) · [Data splits](../datasets/README.md) · [Lab](../experiments/skill-transfer/lab/README.md)

**Frozen development protocol.** [skill-transfer-v1](skill-transfer-v1/protocol.md) fixes 520 development tasks, five mixes, three arms, two caps and the scoring rules. Its evaluation split is empty until independent families arrive. The [equal-budget baselines](../experiments/skill-transfer/lab/MIXED_REPLAY.md) on the five mixes are development evidence only.

**Design 3.0 study.** [v3-transfer-v1](v3-transfer-v1/protocol.md) freezes the 100-record audit and the donor-recipient trial before any data. Nothing has been audited yet.

## Offline checks before a pilot

The [orchestration plan](../../docs/ORCHESTRATION_PLAN.md) starts with a synthetic catalogue preview. Reproduce the native checks from the project root.

```sh
python -B scripts/orchestration_demo.py --check
python -B scripts/orchestration_demo.py --planner fixed
```

The [demonstration](../../core/orchestration/README.md) compares an explicit schedule with local planning. The optional goapauto route requires separate dependencies. Matching outputs test conformance on these examples. For a fresh evaluation, freeze the evidence, available actions, initial state and authority in each comparison. Change only the named variable.

| Question | Intervention | Report |
|---|---|---|
| Does remembering a rejection help? | Compare the same scheduler with and without a scoped objection. | First draft, verified result, errors, abstentions and retries. |
| Does planning help beyond memory? | Give fixed, flat and linked policies the same reviewed skills, history and budget. Change a source of a required fact on held-out cases. | Route found, step actually executed, verified completion and total planning work separately. |
| Can the owner stop work? | Withdraw a grant after the first observation. Deliver a late result for the old plan. | Count stale and unauthorized dispatches. Any unauthorized action stops the trial. |

Keep these results in their own ledger. An action unit in the catalogue, a primitive operation in the text lab and an inference call in the pilot measure different quantities.

## Model-assisted independence study

**Proposed protocol.** The [synthetic results](../experiments/skill-transfer/lab/results/summary.csv) measure bounded search. Measuring real model dependence requires a separate study.

1. Pre-register a task manifest, held-out tests, grading rules and resource limits. Group related repositories together. Keep all test answers out of learning.
2. Freeze the shared library at 0, 100 and 500 relevant verified experiences. At each checkpoint run every task on clean copies with the existing workflow (`control`), personal graph (`personal`) and personal graph plus shared skills (`shared`). Hold personal history, permissions, hardware, time and allowed model assistance fixed. Randomize order and prevent information passing between runs.
3. Record all three rows per task per checkpoint in a private copy of the [template](../experiments/skill-transfer/lab/pilot_template.csv). From the repository root, run `python -B research/experiments/skill-transfer/lab/pilot.py private/measurements.csv`. Reconcile against the manifest to catch tasks missing from all arms.
4. Count a task as independent only if it passes unseen checks without regression, stopping, human intervention, unauthorized disclosure or any local or remote model call, including planning and review. Keep all assigned tasks in the denominator. Stop the study on unauthorized disclosure.

**Proposed decision rule.** At 500 experiences, compare shared with personal on paired tasks. Require at least 10 percentage points more independent successes and at least 10 points fewer tasks using any model. Following the [paired pilot criteria](../../docs/blueprints/shared-skills.md), allow at most 2 points lost in overall correctness and at most 10% growth in total cost per correct result against each of the two baselines. Examine the trend across all checkpoints and report losses by domain. Estimate paired uncertainty by resampling repository families. Treat inconclusive results as unresolved.

The script reports descriptive measures only. Separately count human time, CPU and GPU use, model costs, network traffic, review and amortized learning costs without double counting. Report unmeasured energy as unknown. See [paper §7](../papers/architecture.md).
