# Can shared experience make a personal node more capable and more independent?

**Independent review for maintainers and coding agents · 21 December 2026 · Proposed**

[Integration review](INTEGRATION_REVIEW.md) · [Paired availability audit](../research/experiments/skill-transfer/skill-effect-audit/README.md) · [Skill transfer study](CLAUDE_ROADMAP.md) · [Current engineering plan](ORCHESTRATION_PLAN.md)

**How to read this page now.** This is a dated review of the evidence before [design 3.0](DESIGN_3.md). Its findings about the skill-transfer lab stand, and its freedom tests are still proposals. Design 3.0 took up its main recommendations: one complete learning loop, rival explanations kept side by side, a comparison with simpler memory, and a second owner who tests a lesson again. It added two things this review did not cover: a dedicated reader builds the geometry of each observation, and a seed gives a new node a useful start. The active calendar is the [roadmap](../ROADMAP.md).

**Recommendation.** Investigate one complete learning loop. Keep conflicting explanations in the private world model. Let the local capability graph identify producers of a missing fact, then build a plan for the current goal and grants. Delegate only a step whose requirements still hold. Preserve a rejected prediction and the observation that invalidated it so the next decision can change.

**Update of 22 December 2026.** The [catalogue demonstration](../core/orchestration/README.md) exercises this mechanism in a small, hand-defined domain. A fixed procedure with access to the same objections can also avoid a repeated mistake. To test the value of planning, change which capability can produce a required fact, freeze the router and distinguish finding a new plan from executing and verifying it.

The public benefit is practical. Someone who rejects the network's preferred answer should still be able to inspect the evidence, try another explanation offline and contribute a counterexample without giving away a project. A shared graph is useful when a person can leave the network with a working copy and return with a better idea. AGI remains a research ambition.

**The most important missing comparison is a plain skill library.** Give one recipient the shared skills, examples and outcomes as a flat collection. Give another the same material with links between preconditions, predictions, interventions and counterexamples. Match the search budget and charge for traversing the links. If both outperform personal search equally, we have evidence for sharing. Only a further advantage over that flat collection would support paying for graph-based reasoning on these tasks.

## What changed after replaying the evidence

The original criticism about reproducibility was justified. The [reconstruction and method](../research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md) now include an ordered manifest, code, all 2,580 trial outcomes and tests. This is a retrospective reconstruction with the same lab. Independent replication is still open.

**Two budgets were mixed.** The six-skill search on the 364 new tasks gave the following results. Each returned program matched four examples. A failure means it missed at least one of the sixteen additional checks.

| Operation cap | Passed | Failed | No answer | Coverage | Failed / returned | Failed / assigned |
|---:|---:|---:|---:|---:|---:|---:|
| 600 | 42 | 21 | 301 | 63/364 (17.3%) | 21/63 (33.3%) | 21/364 (5.8%) |
| 1,500 | 105 | 30 | 229 | 135/364 (37.1%) | 30/135 (22.2%) | 30/364 (8.2%) |

More search improved the reliability of a returned answer while increasing the number of wrong answers a user would receive across the workload. Publish both denominators. Call the first **error among returned answers** or **selective risk**. The solver emits no confidence score. An unanswered task has no evaluated candidate, so these counts alone cannot establish a classical false-positive rate.

**Trying shared skills first and keeping them available throughout search are different policies.** At 1,500 operations the fixed initial probe beat personal search 38 to 17 on 66 tasks, then trailed 48 to 51 on 364. At 600 it still led 20 to 17 on the latter set. The first set includes all 30 ordered pairs of distinct familiar skills, exactly what the probe tries. The second wraps a single skill in two other operations. Neither is a fresh test of a learned selector.

Three findings matter for the next decision.

1. **Time ran out.** At 1,500 the probe gained three solves and lost six. All six losses were abstentions. An unsuccessful probe spends 126 operations. Giving those operations back recovered every lost solve. The larger cap of 1,626 is a diagnostic only. Test a smaller probe at the original cap before building a learned router.
2. **Some tasks need more information.** Thirteen pairs share identical visible examples but disagree on the hidden labels. With fixed state and a single deterministic answer based only on those examples, even unlimited search can pass at most 351/364. Let a node ask for a distinguishing example when alternatives disagree. Count its source and cost.
3. **A net gain can hide harm.** At 1,500 the full shared search passed 105 versus 51 personal. It gained 85 solves and lost 31. Report negative transfer as 31/364 across assigned tasks and 31/51 among previous successes. Keep the personal strategy available to the owner. Thirty of the 31 losses fall in the 53 tasks built around the personal triple, where a wider library leaves deeper personal solutions out of budget. On the 30 original controls built without a familiar triple, personal search passes 11, full sharing 3 and the probe 9. The winning fixed policy therefore depends on the share of related tasks, so the next suite should vary that share ([per-cluster analysis](../research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md#where-the-losses-come-from)).

These are synthetic text transformations with 14 primitives and six reusable triples. The separate four-operation [peer demo](../research/experiments/skill-transfer/graph.py) illustrates a different mechanism. No language model took part. This experiment measures search order and transfer. It cannot demonstrate declining model dependence.

## What to build in 90 days

**Historical calendar.** The windows below date from 21 December 2026 and are no longer a schedule. Their work now sits inside the phases of the [roadmap](../ROADMAP.md#the-active-sequence-proposed). The decision evidence still applies. The original proposal supplies evaluation milestones for the [orchestration plan](ORCHESTRATION_PLAN.md). Use the [architecture](architecture/README.md) and [world-model trial](../core/world-model/trial.py) to design controls. Keep the public catalogue examples out of the blind test set.

| Window | Work | Decision evidence |
|---|---|---|
| Days 1–30 | Freeze new task families, hidden checks, caps and scoring rules before tuning. Keep related projects and generated variants in the same split. | Publish a reproducible baseline for personal, full shared and fixed probe search. Reserve a fresh evaluation split. |
| Days 31–60 | Record a hypothesis, predicted effect, falsifier and resource cap before each trial. Compare the planned intervention with a control. Append the outcome and any counterexample. Revise a scoped rule and retain the prior version. | Show one future decision changed by past evidence. Compare against the same system with updates disabled. |
| Days 61–90 | Compare a shorter fixed probe, an evidence-based choice and an optional request for one extra example. Charge selection and queries. Give controls the same access to examples. Keep final labels sealed. | Publish paired gains, losses, abstentions, error rates and cost by family. Have another maintainer design fresh cases. Publish a negative result if the rule fails. |

**A concrete learning test.** A node predicts that two familiar skills will solve a task cheaply. It records a failed probe and the personal solution it displaced. On similar training cases it revises the probe allowance. Freeze the revision before testing on new families. Compare to the best fixed allowance chosen on development data. Remove the evidence update and rerun. If fixed scheduling performs equally well, keep the simpler schedule. If an extra example helps, test information gathering separately from scheduling. Never give the selector a task ID, generating program, group label or final grader output.

**A minimal handoff between people.** The first node keeps prompts, code and raw traces private. With permission it exports a scoped claim, versioned skill reference, predicted effect, synthetic fixture, counterexample, provenance and reuse terms. A second node imports that packet as data and tests the prediction on a different project. It can publish a conflicting observation without editing the original claim. Each owner decides which version guides the next action. This round trip can run through two local folders before any network service exists.

## Preserve capability while measuring independence

Run the [existing pilot](../research/benchmarks/README.md) at 0, 100 and 500 relevant experiences on identical assigned cases. Compare the existing workflow, personal graph and personal plus shared graph. Predeclare quality and cost tolerances. Include the pilot's proposed thresholds in any public report.

- **Maximum capability.** Measure the fraction passing held-out checks without regressions using the strongest configuration selected in advance within the owner's permissions and budget. No choosing a different winner after seeing each test result.
- **Independent capability.** Count verified solves without any local or remote model call, human intervention or unauthorized disclosure, divided by all assignments. An offline local model still counts as model use. Report human-assisted clarification separately.
- **Reliability and cost.** Show coverage, both error rates, paired transfers and uncertainty across independent families. Include failed attempts, learning, computation, model calls, human time and review. Show the Pareto frontier for comparable runs. A cheaper run that breaches a predeclared quality floor fails the release test. Stop on unauthorized disclosure.

A claim of reduced dependence needs a baseline that actually uses models. Track changes over experience against a frozen graph and an equally resourced personal graph. A second node must reproduce a gain on its own tasks before calling that gain a benefit of sharing.

## Freedom as behavior people can test

| Proposed guarantee | Acceptance test |
|---|---|
| No paid gate on a core operation | On a clean machine with local dependencies, no account, no network and no entitlement, create, search, test, learn, export and reimport a graph. Run the same fixtures after a hosted subscription expires. Require equal local functionality. |
| Freedom to disagree | Import conflicting scoped claims without a machine verifier. Keep both and their provenance through export. An inconclusive check leaves the question open. Success changes confidence only within the tested scope. |
| Control over disclosure | Use a model answer privately. Decline sharing and check that no prompt, code, trace or derived record leaves the device. Review the exact packet, rights, purpose and destination before release. |
| Control over action | Default a newly proposed external job to a dry run. Reject a changed destination, expired grant, exceeded budget or revoked permission before side effects. Allow bounded, preapproved local trials to continue offline. |
| Freedom to change suppliers | Disconnect the default registry, restore from another mirror, reject its ranking and rerun locally. Duplicating a record on ten mirrors must add no independent evidence. |
| Control over executable content | Import a native or neural skill description. Confirm zero automatic downloads, installs, model loads or executions. An explicitly chosen local installation can bind the description to a reviewed implementation. |

I would keep these as proposed tests in a future `FREEDOM.md` alongside the [consent contract](../privacy/consent/README.md) and [security guidance](../SECURITY.md). A permanent ban on obtaining a model or program from another person would restrict the owner's choices. Keep graph synchronization data-only. Separate software installation from receiving knowledge. Apply the same rule to scripts and verifiers. A passing test never grants execution rights.

A verifier can supply scoped evidence without becoming the admission authority for thought. Preserve human observations and objections too. Distinguish a replay in CI, an independent operator repeating it, and an independent test on new cases. Run untrusted submissions without secrets, publication privileges or network access. Optional hosting and support can fund maintenance. The core must remain usable after cancelling them. Keep the [MIT code license](../LICENSE) and record redistribution rights per contribution.

## Original recommendations of 21 December 2026

| File | Recommendation |
|---|---|
| `FREEDOM.md` | Review concrete tests with maintainers and label each proposed, implemented or passing. Avoid promising ten guarantees by count. |
| `docs/STRATEGY.md` | Use this review and the replay as the basis for a decision. The proposals have no policy status yet. |
| `docs/architecture/README.md` | Keep B01–B12. Treat B13–B20 and larger type catalogs as research questions. Add a contract when a measured failure or an ownership boundary requires it. |
| `ROADMAP.md` | Preserve the capability milestones. Retain the 90-day experiment and its explicit stop decision as a research track. |

For later external evaluation, [ARC-AGI-3](https://arcprize.org/arc-agi/3) supports interactive reasoning research. A [first-party audit of SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) flags test quality and contamination concerns for frontier coding comparisons. Use versioned tasks and fresh cases for claims about learning. Neither benchmark alone answers whether one person's experience helps another.
