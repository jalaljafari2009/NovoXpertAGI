# M4 reuse policy · reuse, investigate or abstain

[Specifications](README.md) · [Engineering plan, M4](../ORCHESTRATION_PLAN.md) · [Evaluation roadmap](../CLAUDE_ROADMAP.md) · [Mixed replay](../../research/experiments/skill-transfer/lab/MIXED_REPLAY.md) · [Strategy replay](../../research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md) · [Frozen protocol](../../research/benchmarks/skill-transfer-v1/protocol.md)

**Status: proposed (task T12).** Documents only. No policy code exists and no policy was fitted or scored for this page. T13 starts only if the owner approves. This page grants no authority to change a default, connect a model or publish.

## 1. The decision for the owner

**Recommendation: approve a limited T13.** Build one small table, off by default, and run it once on the development data. Keep it or drop it by the rules in section 7.

**What T13 cannot show.** The present data cannot establish that a learned policy beats a fixed rule. The policy's designers wrote every family, and even a perfect choice per family leaves little room at the primary budget (section 5). A good result would mean "keep as an option and test on independent families" ([T11](../TASKS.md)). A bad result is enough to drop the table. If the owner wants evidence for a default, T13 will not supply it, and waiting for T11 is a reasonable answer.

## 2. What is decided and what may be seen

For each task, before any search, the policy picks one action. The lab arms are the frozen ones from `solve()`.

| Action | In the lab replay | In the local planner |
|---|---|---|
| Local work | `personal` | Use the owner's own skills |
| Reuse | `shared_6` | Allow the matching shared skills |
| Investigate | `probe`, which spends up to 126 units before personal search | Ask for one missing fact, at most once per task |
| Abstain | No search, no answer | Stop with a typed gap |

The lab has no separate source that could answer a question. Asking is therefore tested only on the invented catalogue cases and has no part in the pass counts.

| The policy may read | The policy must never read |
|---|---|
| The four visible input and output pairs | Hidden examples or any grader result for this task |
| The cap and the units left | Task ID, family, generator, `relation` label or mix percentage |
| Library and verifier revisions | The target program |
| Eligible skills after grants, bindings and exclusions | Any arm's outcome or operation count on this task |
| The approved table, fitted on other families | Outcomes from the family being scored |

The mix percentage matters most here. A rule such as "personal below 50% related" cannot be deployed, because nobody knows the share in advance.

## 3. The smallest policy worth trying

**One feature.** Apply each of the six shared triples to the visible *outputs*. If a triple leaves all four outputs unchanged, the goal already satisfies that skill's effect. This gives three buckets:

- `own`: the personal triple leaves the outputs unchanged.
- `other`: the personal triple does not, but another shared triple does.
- `none`: no triple does.

**Table.** The key is (library revision, verifier revision, cap, bucket), so two caps give six cells. Each cell stores assignments, contributing families, and passes, hidden failures, abstentions, gains and losses against `personal` for each arm. Support and objections stay in separate columns. A person can read the whole table.

**Update rule, fitted once offline.**

1. A cell with fewer than 20 training assignments, or fewer than two training families, says `personal`.
2. If no arm passes any training task in the cell, it says abstain.
3. Otherwise take the arm with the largest gains minus losses against `personal`, if that is above zero. Ties go to `personal`, then `probe`, then `shared_6`.
4. A new library or verifier revision starts with an empty table, which means `personal` everywhere.

**Accounting.** The feature applies six triples of three operations, so it costs 18 units. They are charged against the same cap, leaving 582 or 1,482. In the frozen [trials](../../research/experiments/skill-transfer/lab/mixed_results/skill-transfer-v1/trials.csv), no recorded pass falls in the last 18 units at 600. At 1,500, up to two passes per arm and mix do. T13 must rerun `solve()` at the reduced cap, because a search near its limit can continue with cheaper steps. Fitting cost is reported separately.

**Does the feature carry any signal?** For this page, buckets were counted over the 240 distinct tasks of the mixes, using family labels but no policy outcome.

| Tasks | `own` | `other` | `none` |
|---|---:|---:|---:|
| 120 related | 37 | 73 | 10 |
| 120 unrelated | 16 | 9 | 95 |

The separation is largely planted. A wrapped task has only one operation after its triple, so the triple's effect often survives in the output. Expect less on real work. The choice was also not blind: the published family results were known when this feature was proposed. T13 must pin these counts in a test.

## 4. The fixed rules to beat

**A. Best fixed policy per mix, chosen in hindsight.** Passes out of 120, from the [mixed replay](../../research/experiments/skill-transfer/lab/MIXED_REPLAY.md):

| Related share | At 600 (primary) | At 1,500 |
|---:|---|---|
| 0% | `personal` 14 | `personal` 39 |
| 25% | `personal` 13 | `shared_6` 39 (`personal` 36, no clear winner) |
| 50% | `shared_6` 17 | `shared_6` 51 |
| 75% | `shared_6` 22 | `shared_6` 61 |
| 100% | `shared_6` 21 | `shared_6` 67 |

**B. Best single fixed policy.** On the 240 distinct tasks, `shared_6` passes 28 at 600 and 86 at 1,500, against 17 and 61 for `personal`. Unlike A, this rule can be deployed.

**C. The same feature with no learning.** A hand-written table: `own` uses `personal`, `other` uses `shared_6`, `none` uses `personal`. It pays the same 18 units. If it does as well as the fitted table, the feature did the work and learning added nothing. Its score was deliberately not computed for this page.

**D. Updates disabled.** The empty table, which is `personal` after the 18-unit charge.

## 5. What the data can and cannot tell us

- **Nothing is independent.** Maintainers designed the families, the arms and now the feature. The evaluation split is `missing`.
- **Few clusters.** The mixes draw on eight families, six of them built around one triple each. The mixes are nested, so five mixes are not five confirmations.
- **Rule A has no published uncertainty estimate.** The [cluster intervals](../../research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md#intervals-that-resample-clusters) from T10 cover only the 364 wrapped tasks, which are all related. They include no unrelated task and no mix, so they say nothing about where `personal` or `shared_6` wins as the related share changes. The [mixed replay](../../research/experiments/skill-transfer/lab/MIXED_REPLAY.md#limits) has no intervals either. The winners in section 4 are point counts.
- **No per-family interval is possible with that method.** Each family is a single cluster, so there is nothing to resample inside it. Families get counts only.
- **There is little to win at 600.** The table below gives a perfect selector that always knows the best arm for each family, with no feature charge.

| Related share | Rule A at 600 | Perfect family choice | Families with any gain | Chance that a resample contains none of them |
|---:|---:|---:|---:|---:|
| 0% | 14 | 14 | 0 of 2 | 100% |
| 25% | 13 | 18 | 1 of 8 | 34% |
| 50% | 17 | 24 | 3 of 8 | 2.3% |
| 75% | 22 | 25 | 3 of 8 | 2.3% |
| 100% | 21 | 23 | 2 of 6 | 8.8% |

A 95% cluster interval excludes zero only if the last column is below 2.5%. So at 0%, 25% and 100% even this perfect selector could not show a reliable gain over rule A. At 50% and 75% it barely could, and one losing family could undo it. At 1,500 there is more room (39, 59, 70, 80 and 85 passes against 39, 39, 51, 61 and 67), but the 0% and 100% mixes remain undecidable for the same reason.

**What this means.** "Beat the fixed rule at every mix" cannot be met at 0% by choosing per family. The realistic target is to match rule A everywhere and beat rule B overall, without being told the mix.

These ceilings are derived from [families.csv](../../research/experiments/skill-transfer/lab/mixed_results/skill-transfer-v1/families.csv): take the best arm's passes in each family and sum them per mix. They describe the headroom above rule A, not the uncertainty of rule A itself. The last column is (1 − k/n)<sup>n</sup> for k gaining families out of n.

**The journal cannot train this policy.** All 31 passes that `shared_6` loses on the wrapped tasks at 1,500 are abstentions: the wider search ran out of budget. The [M1 journal](../../core/orchestration/journal.py) treats only a rejection as evidence, correctly, so it never sees this harm. Learning it needs both arms run on the same task. T13 therefore fits from offline paired results and leaves the journal schema unchanged.

## 6. Evaluation

1. Before any fit, commit the feature, thresholds, rules A to D and the gates below. Also publish the missing mix intervals: `shared_6` and `probe` against `personal`, for each mix and cap, resampling the families in that mix. This is a precondition for the fit, not for approval. It needs only the frozen `families.csv`. The 0% mix has two families, so mark its interval as uninformative. The results may not change the gates.
2. Leave one family out. Fit on the other seven of the eight mix families, using each task once, then score the held-out family. Repeat for all eight and assemble the five mixes from those held-out decisions. This guards against memorizing a family. It does not make the evidence independent, and the shared library still contains the held-out family's triple.
3. Give every arm the same visible pairs, library order, verifier and cap. The fitted table and rules C and D pay for the feature. Rules A and B do not need it.
4. For each family, mix and cap report assignments, passes, hidden failures, abstentions, failed/returned, failed/assigned, wins and losses against `personal` and against rules A to C, units spent, and how often each action was chosen. Undefined ratios stay undefined.
5. Report paired intervals per mix and over the 240 tasks for the fitted table against rules A to C, resampling whole families with a fixed seed. [cluster_intervals.py](../../research/experiments/skill-transfer/lab/cluster_intervals.py) reads only the wrapped suite, so this needs an extension. The intervals describe spread and are not a gate.
6. Write to a new results directory with a byte-identical `--check`. Leave the manifest and frozen results unchanged.

## 7. Acceptance and stop conditions, fixed before any fit

**Keep the table as an option, off by default, only if all of these hold.**

| Gate | Requirement |
|---|---|
| K1 | At 600, passes are at least equal to rule A at every mix |
| K2 | At 1,500, passes are at most 2 of 120 below rule A at any mix. The feature charge alone can cost that much |
| K3 | On the 240 distinct tasks, passes exceed rule B at 600 and are no lower at 1,500 |
| K4 | On the same 240 tasks, passes exceed rule C at 600 and are no lower at 1,500 |
| K5 | Hidden failures are at most 2 of 120 above rule A's policy at every mix and cap |
| K6 | All tests in section 9 pass |

**Drop the learned table if K1, K2, K3 or K5 fails.** `personal` stays the default. **If only K4 fails**, drop learning and keep rule C as the candidate for the independent test, provided rule C itself passes the other gates.

**One run.** No second feature, threshold or rerun follows a disappointing result. A leak or an accounting error voids the run: fix the defect, record both results and do not tune. Publish the losses either way.

**M4 closes as a negative result** if the table and rule C both fail K1, K2, K3 or K5. Reopening it needs independent families or a new approved proposal.

**No outcome on this data changes a default.** That needs at least three independent families, a protocol frozen beforehand and a paired interval above zero against the strongest fixed rule, as the [roadmap](../CLAUDE_ROADMAP.md#4-decide-whether-the-graph-earns-its-cost) requires.

## 8. The owner stays in control

- **Order of checks.** Goals, grants, bindings, exclusions and budget are applied first, by the existing [planner](../../core/orchestration/planning.py). The table then chooses among what remains. It returns an action name and cannot add a grant, goal, skill or unit.
- **Local objections win.** A skill excluded by a local counterexample stays excluded, whatever the table says.
- **Opt-in and visible.** The owner approves a specific table revision and can inspect, edit, freeze or delete it. Each decision names the cell, its counts and the reason. The owner can override any choice.
- **No automatic learning.** Using the table does not update it. A new fit is a new revision that needs approval.
- **No exploration on the owner's tasks**, no model call and no network. An imported claim cannot change a cell.

## 9. Tests T13 must have

1. Reuse, investigate, local work and abstain are each chosen on an invented case.
2. An unseen sibling in the same cell gets the revised choice. A control in another cell stays unchanged.
3. Removing the deciding observations restores the earlier choice. Disabling updates gives rule D. Disabling graph edges leaves the choice unchanged, because this table does not use them.
4. Changing hidden examples, task ID, family, relation or mix never changes a decision. The policy function does not accept these fields.
5. No held-out family contributes to the table that scores it.
6. The feature charge and all search work stay within the cap. A budget below 18 units skips the feature and uses `personal`.
7. Thin cells, ties and new library or verifier revisions fall back as written.
8. A revoked grant, a missing binding or a local exclusion beats a favorable cell. The table cannot change the `View`.
9. A missing fact produces one question, then abstention. It is never asked twice.
10. The bucket counts in section 3, rules A and B, and the replay bytes are pinned.

## 10. Rollback

T13 should add `core/orchestration/policy.py`, a replay script, its results and tests, with no journal migration and no change to `solve()`. With no approved table the planner behaves as it does today, and the existing `orchestration_demo.py --check` must still pass. Rolling back means deleting the table or reverting one commit. Keep the result files even if the policy is dropped.

## 11. Questions for the owner

| # | Question | Recommendation |
|---:|---|---|
| 1 | Approve T13 now, wait for independent families, or drop M4? | Approve the limited T13. It is small and offline, and it can rule the idea out. Choose waiting if only evidence for a default is worth the effort |
| 2 | Are the pass gates right: no loss at 600, at most 2 of 120 at 1,500? | Yes. 600 is the protocol's primary budget |
| 3 | How much is a wrong answer worth against a solved task? | Set no exchange rate yet. Cap extra hidden failures at 2 of 120 and report both counts |
| 4 | If the hand-written rule C does as well, do we drop learning? | Yes. Prefer the simpler rule |
| 5 | May the table bring back a skill that a local counterexample excluded? | No, not in T13. Weighing support against objections needs its own review |
| 6 | May the policy learn from live work? | No. It would need paired runs on the owner's tasks and a separate proposal |
| 7 | Must the mix intervals exist before T13? | Yes, before the fit, as T13's first step or a T10 follow-up. They show how firm rule A is. They cannot make the data independent, so approval need not wait |
| 8 | Who designs the independent families, and when? | Start looking now under [issue #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9). Every stronger claim waits for them |
