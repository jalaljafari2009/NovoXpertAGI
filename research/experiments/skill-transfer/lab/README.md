# Open Skill Graph · Offline lab

[Project](../README.md) · [MIT license](../LICENSE) · [Paired skill availability audit](../skill-effect-audit/README.md) · [Strategy replay](STRATEGY_REPLAY.md) · [Mixed-workload replay](MIXED_REPLAY.md)

Can a useful sequence of operations learned in one place help another person solve a fresh problem within the same search budget? This small experiment lets you inspect every step, including cases where sharing makes things worse.

## Reproduce it

From the experiment directory `research/experiments/skill-transfer/`, use Python 3.10 or later with the standard library. The reference run used 3.12. The first two scripts regenerate the six files under `results/`. The lab runs independently of the main demo. It needs no network, model, account or GPU.

```sh
cd lab
python -B experiment.py
python -B robustness.py
python -B -m unittest -v
```

## What happens

1. [Fixtures](fixtures.py) generate histories for six simulated contributors and one recipient. For example, three operations together can turn `"  Red    Fox "` into `"red-fox"` by collapsing whitespace, folding case and replacing spaces with hyphens.
2. [The learner](skills.py) checks each past solution against its examples. A sequence of three operations must appear in at least two distinct successful programs to become a local skill. Two different simulated contributors must submit the same skill before the registry offers it.
3. [The experiment](experiment.py) searches a graph of possible outputs for four visible input–output pairs. One edge applies a primitive or a whole skill. Every primitive applied to the current vector costs one unit, so a three-step skill costs three. A candidate program can contain at most six primitives. The grader checks the first match on 16 additional inputs hidden from the solver.
4. [The tests](test_lab.py) check budgets, permission matching, packet structure, revocation and scoring. The six distinct [synthetic packets](results/shared.json) contain only the lab language version, operation names and MIT terms.

All participants and approvals are simulated in one process. Only synthetic inputs belong in this demonstration. The lab automatically approves its synthetic packets. There is no identity verification or proof of confidentiality. The order of operations alone could reveal sensitive knowledge. The lab packet format is scoped to this experiment.

## How many tasks passed?

Each cell counts successes out of the same 66 synthetic tasks. The recipient has one personal skill. The last two columns include that skill and the candidates available after three or six contributors.

| Primitive budget per task | 14 primitives alone | Personal | Three contributors | Six contributors |
|---:|---:|---:|---:|---:|
| 100 | 0 | 0 | 1 | 1 |
| 300 | 1 | 3 | 6 | 6 |
| **600** | **3** | **4** | **13** | **24** |
| 1,500 | 12 | 17 | 17 | 32 |

At 600 units, the six-contributor library solved 23 of 30 tasks designed to combine familiar skills, compared with 2 for the personal library. **On 30 unrelated tasks it fell from 2 to 1.** All branches abstained on 6 tasks outside the language. Of the 66 tasks in the six-contributor branch, 38 ended without a match and 4 matched the visible examples but failed the hidden check. Inspect [all 1,056 trials](results/trials.csv) by budget, arm, group and task, or read the [summary](results/summary.csv).

[Follow-up checks](robustness.py) were designed after seeing the first results. Removing seven tasks with duplicate outputs on a finite probe left 3 personal and 17 shared successes out of 59. [Twenty shuffled libraries](results/shuffles.csv) kept the personal skill and rearranged the other operations. They solved 3 to 8 of 66. In a [separate diagnostic](results/paired_interventions.csv), the evaluator used the known answer to supply the right pair of skills. Fifteen of 30 tasks succeeded only when both were supplied. This diagnostic assumes ideal selection. See the [full counts](results/secondary.json).

The workload deliberately contains repeated patterns. An operation count leaves out differences in CPU time and the cost of learning. These figures do not estimate real model usage, energy savings or general programming ability.

**Try a replication.** In a separate copy, change the unrelated-task seed in `fixtures.py`. Keep the original budgets, report both wins and losses by group, and label your run as a variant. The reference tests pin the original figures.

## A future pilot with real tasks

Keep measurements private. Copy [the empty template](pilot_template.csv) to `measurements.csv` in this folder. Register tasks in advance, isolate related repositories from training and evaluate the same tasks on clean copies under comparable budgets. Freeze the library at each checkpoint. Randomize execution order. Keep stopped tasks in every denominator.

| CSV columns | What to record |
|---|---|
| `cohort`, `repo_family`, `task` | Checkpoint and local pseudonymous identifiers |
| `arm` | Three rows per task and checkpoint, one each for the existing workflow (`control`), personal library (`personal`) and personal plus shared library (`shared`) |
| `passed_holdout`, `regression` | Hidden check passed, existing behavior broken |
| `human_help`, `stopped`, `unauthorized_export` | Any human help after assignment, unfinished task, unauthorized disclosure |
| `local_calls`, `remote_calls`, `tokens` | All model calls, including planning and review, and total input plus output tokens |
| `human_seconds`, `cpu_seconds`, `gpu_seconds`, `wall_seconds` | Human effort, processor use, accelerator use and elapsed time rounded up to whole seconds |

Use 0 or 1 for the five flags and nonnegative integers for counters. Run the [scorecard](pilot.py) from this folder after filling all three rows for each task.

```sh
python -B pilot.py measurements.csv
```

A correct task passes the hidden check without regression or stopping. An independent success also has no human help, model calls or unauthorized disclosure. Halt the pilot on any unauthorized disclosure. The script rejects empty, duplicate and incomplete rows. Compare against the preregistered task list to detect entirely omitted tasks. Evaluate uncertainty across repository families and account separately for the cost of developing, checking and distributing skills. The script reports descriptive results only.
