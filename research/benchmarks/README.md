# Independence pilot

[Research](../../RESEARCH.md) · [Roadmap](../../ROADMAP.md) · [Data splits](../datasets/README.md) · [Lab](../experiments/skill-transfer/lab/README.md)

**Proposed protocol.** The [synthetic results](../experiments/skill-transfer/lab/results/summary.csv) measure bounded search. Measuring real model dependence requires a separate study.

1. Pre-register a task manifest, held-out tests, grading rules and resource limits. Group related repositories together. Keep all test answers out of learning.
2. Freeze the shared library at 0, 100 and 500 relevant verified experiences. At each checkpoint run every task on clean copies with the existing workflow (`control`), personal graph (`personal`) and personal graph plus shared skills (`shared`). Hold personal history, permissions, hardware, time and allowed model assistance fixed. Randomize order and prevent information passing between runs.
3. Record all three rows per task per checkpoint in a private copy of the [template](../experiments/skill-transfer/lab/pilot_template.csv). From the repository root, run `python -B research/experiments/skill-transfer/lab/pilot.py private/measurements.csv`. Reconcile against the manifest to catch tasks missing from all arms.
4. Count a task as independent only if it passes unseen checks without regression, stopping, human intervention, unauthorized disclosure or any local or remote model call, including planning and review. Keep all assigned tasks in the denominator. Stop the study on unauthorized disclosure.

**Proposed decision rule.** At 500 experiences, compare shared with personal on paired tasks. Require at least 10 percentage points more independent successes, at least 10 points fewer tasks using any model, at most 2 points lost in overall correctness and at most 10% growth in total cost per correct result. Examine the trend across all checkpoints and report losses by domain. Estimate paired uncertainty by resampling repository families. Treat inconclusive results as unresolved.

The script reports descriptive measures only. Separately count human time, CPU and GPU use, model costs, network traffic, review and amortized learning costs without double counting. Report unmeasured energy as unknown. See [paper §7](../papers/architecture.md).
