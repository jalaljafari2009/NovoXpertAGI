# When does trying shared skills first help?

At a budget of 1,500 operations, trying shared triples and pairs first raised the number of passes from 17 to 38 on the original 66 tasks. On 364 differently constructed tasks it reduced passes from 51 to 48. A policy that searches with all six skills throughout solved 105 of those 364 tasks, yet lost 31 cases the personal library had solved. Both the task mix and the cost of search order matter.

This is a **post hoc replay** of two exploratory comparisons using the [offline lab](README.md). The policy and the second workload were designed after inspecting the original workload. The measurements concern symbolic search on synthetic text. They provide no estimate of model calls saved, real-world coding performance or progress toward general intelligence.

## Reproduce the evidence

Run from this directory with Python 3.10+ and the standard library. The reference files were generated with Python 3.12. The replay works offline.

```sh
python -B strategy_replay.py --check
python -B -m unittest -v test_strategy_replay
python -B cluster_intervals.py --check
```

The [replay](strategy_replay.py) regenerates three files in memory and compares their bytes with the committed copies. To keep a new copy, use `python -B strategy_replay.py --out my-replay` with a directory that does not yet exist. The [tests](test_strategy_replay.py) also compare all 264 overlapping trials against the original lab, check the finite filter, measure ambiguity and pin the paired outcomes.

- [wrapped.csv](strategy_results/wrapped.csv) lists the 364 target programs in generation order. Each space-separated sequence runs from left to right.
- [trials.csv](strategy_results/trials.csv) records 430 cases and 2,580 policy-budget outcomes. Use `group` and `task` together as the key. The `wrapped` group joins to the manifest by task number. Each status column has a matching operation count.
- [summary.json](strategy_results/summary.json) gives the 12 combinations of suite, budget and policy, including counts, two error rates and total operations.

## How tasks were selected

**Original.** Use [make_tasks](fixtures.py) unchanged. The 66 cases include 30 ordered pairs of distinct familiar triples, 30 seeded controls without a familiar triple and 6 unsupported tasks. Keep the original per-task substitutions and all duplicate behaviors.

**Wrapped.** Use the six sorted triples from [aggregate](experiment.py), including the personal one. For each triple take the 11 remaining primitives from the [14-operation language](skills.py) in lexicographic order. Iterate ordered pairs of distinct remaining primitives in that order. Put the first before the triple and the second after it. This gives 6 × 11 × 10 = 660 candidates.

Deduplicate on the ten inputs in `PUBLIC_CAL + VISIBLE`. Seed the set of seen output vectors with every defined target program from the original suite and every program in the six simulated client histories and the recipient's history. Run those programs on the same ten inputs without task-specific substitutions. Keep only the first unseen vector and immediately add it to the set. This leaves 364 programs. The solver receives only the four unmodified `VISIBLE` examples. The grader checks the 16 unmodified `HIDDEN` examples. The six calibration inputs serve only to build the suite.

This construction favors tasks with a familiar skill in the middle. The first suite includes many exact pairs of familiar skills. Both suites reuse the lab's primitives, examples and histories. The hidden examples are public in the source and withheld from the solver. Selection bias limits what can be inferred beyond these two suites.

## How search spends its budget

Every primitive applied to the four visible strings costs one unit. The maximum returned program length is six. Grading, library construction and fixture generation are outside this search budget.

- **personal** runs the lab's breadth-first search with one personal triple. At each state, sorted primitive edges precede sorted triples.
- **shared_6** uses the same search with the six triples from the simulated contributors.
- **probe** tries the first sorted triple once, checks it, then tries each of the six triples on that cached result, including the first triple again. It repeats this order for each possible first triple. It returns on the first visible match. If all probes miss, they have spent 6 × (3 + 6 × 3) = 126 units. Personal search starts from scratch with the remaining budget.

All policies stop at their first visible match. A match earns a **pass** only if it also passes every hidden example. A **hidden failure** is a visible match that fails at least one hidden example. An **abstention** means no visible match was returned. These policies produce no confidence estimates.

## Paired outcomes

Each win is a pass where personal failed or abstained on that same task and budget. Each loss is a personal pass where the other policy failed or abstained. A net gain can therefore coexist with losses on individual tasks.

| Suite | Budget | Policy | Pass | Hidden failure | Abstain | Wins | Losses |
|---|---:|---|---:|---:|---:|---:|---:|
| Original | 600 | personal | 4 | 5 | 57 | 0 | 0 |
| Original | 600 | shared_6 | 24 | 4 | 38 | 21 | 1 |
| Original | 600 | probe | 30 | 6 | 30 | 27 | 1 |
| Original | 1,500 | personal | 17 | 7 | 42 | 0 | 0 |
| Original | 1,500 | shared_6 | 32 | 7 | 27 | 23 | 8 |
| Original | 1,500 | probe | 38 | 8 | 20 | 23 | 2 |
| Wrapped | 600 | personal | 17 | 2 | 345 | 0 | 0 |
| Wrapped | 600 | shared_6 | 42 | 21 | 301 | 32 | 7 |
| Wrapped | 600 | probe | 20 | 4 | 340 | 4 | 1 |
| Wrapped | 1,500 | personal | 51 | 8 | 305 | 0 | 0 |
| Wrapped | 1,500 | shared_6 | 105 | 30 | 229 | 85 | 31 |
| Wrapped | 1,500 | probe | 48 | 8 | 308 | 3 | 6 |

Two denominators answer different questions. For `shared_6` on wrapped tasks at 600, **21 of 63 accepted answers** failed (33.3%), or **21 of 364 assignments** (5.8%). At 1,500, **30 of 135 accepted answers** failed (22.2%), or **30 of 364 assignments** (8.2%). The 42 passes and 30 hidden failures belong to different budgets. The summary records `wrong_per_accept` as null when there are no accepts.

## Where the losses come from

The wrapped tasks are not 364 independent samples. Each one is built around one of six triples, so outcomes cluster by triple. Splitting the 1,500-operation results by the middle triple shows that almost all negative transfer has one mechanism.

| Middle triple | Tasks | personal | shared_6 | shared_6 hidden failure | Losses vs personal |
|---|---:|---:|---:|---:|---:|
| The personal triple | 53 | 47 | 17 | 0 | 30 |
| The five other triples | 311 | 4 | 88 | 30 | 1 |

Thirty of the 31 losses occur on tasks the personal library already handles. Adding five triples widens every search step from 15 to 20 edges, so deeper personal solutions no longer fit in the budget. Gains and hidden failures are likewise concentrated in a few clusters. Report results per family and treat the effective sample size as closer to six than to 364.

Every wrapped task contains a shared triple, so this suite favors sharing by construction. Only the 30 original controls were built without a familiar triple. There, at 1,500 operations, personal search passes 11, `shared_6` passes 3 and `probe` passes 9. The probe's main value on this evidence is protection against irrelevant knowledge. Which fixed policy wins therefore depends on the share of related tasks. A follow-up should mix related and unrelated tasks at 0, 25, 50, 75 and 100 percent and require any learned selector to beat the best fixed policy at every mix. The test `test_losses_concentrate_where_the_personal_skill_applies` pins these counts.

## Intervals that resample clusters

The [cluster script](cluster_intervals.py) reads `trials.csv` and `wrapped.csv`, groups the wrapped tasks by middle triple and reports passes, hidden failures, wins and losses per cluster for each policy and budget. For each policy it estimates the difference in pass rate against personal search on the same tasks. It then draws 10,000 bootstrap samples of six clusters with replacement, with a fixed seed, and takes the 2.5th and 97.5th percentiles. Run `python -B cluster_intervals.py --check` to recompute the [frozen output](cluster_results/cluster_intervals.json). The [test](test_cluster_intervals.py) pins all four intervals.

| Budget | Policy | Pass-rate difference vs personal | 95% cluster bootstrap interval |
|---:|---|---:|---|
| 600 | shared_6 | +0.069 | −0.005 to +0.141 |
| 600 | probe | +0.008 | −0.006 to +0.025 |
| 1,500 | shared_6 | +0.148 | −0.130 to +0.312 |
| 1,500 | probe | −0.008 | −0.052 to +0.022 |

Every interval includes zero. At 1,500 the pooled gain for `shared_6` of 54 passes out of 364 depends on which clusters are drawn. Samples heavy in the personal cluster, where it loses 30 tasks, turn it negative. These intervals show how much the pooled estimate moves when whole families are swapped in or out. They are not confidence intervals with reliable coverage. Six clusters allow only 462 distinct resamples, the percentile method is crude at this size and the six triples are not a random draw from any population of skills. The intervals also say nothing about hidden failures, other budgets or tasks without a familiar triple. Treat them as a warning against reading the pooled counts as precise, not as evidence that either policy helps or hurts.

## Two failures that call for different experiments

**Search budget.** On wrapped task 32, personal search succeeded at operation 1,397. The probe spent 126 units without a match, leaving only 1,374 of 1,500 for the same search. The same mechanism accounts for every personal pass lost by the probe on this workload. At 1,500, all six losses (32, 34, 37, 38, 39 and 40) were abstentions. At 600 the only loss was task 229.

The extra [budget diagnostic](test_strategy_replay.py) checks that reducing the personal budget by 126 reproduces each of those misses. It then adds 126 operations to the probe's cap and reruns all 364 cases. All seven misses across the two budgets become passes again.

| Probe cap | Pass | Hidden failure | Abstain |
|---:|---:|---:|---:|
| 726 | 21 | 4 | 339 |
| 1,626 | 54 | 9 | 301 |

These runs spend **more** than the main comparison allows. They isolate the cost of the initial probe. They cannot establish equal-budget superiority. An equal-budget follow-up could stop the probe early to reserve more work for personal search.

**Missing information.** The 364 wrapped programs produce only 338 distinct visible target vectors. Thirteen pairs have identical visible examples and conflicting hidden labels. For instance, tasks 37 and 43 differ in whether adjacent slashes are collapsed before or after converting backslashes. Their outputs disagree on the seventh hidden input.

A deterministic policy with a fixed library and budget that sees only the four example pairs, receives no task identifier or other side information, and returns one program per task must give the same answer to each member of a pair. It can solve at most one of each conflicting pair. Even unlimited search under those assumptions has a ceiling of **351/364**. This upper bound assumes no other failures. It makes no claim that any policy achieves it. A useful follow-up would let the solver request one discriminating example from a separate source and charge for it. Freeze the new evaluation suite before tuning the selection policy.
