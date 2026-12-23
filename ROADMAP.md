# A roadmap measured in capabilities

[Design 3.0](docs/DESIGN_3.md) · [Status](docs/STATUS.md) · [Task board](docs/TASKS.md) · [Research](RESEARCH.md) · [Pilot](research/benchmarks/README.md) · [Worktrees](docs/worktrees.md)

This page has one active sequence, the [first 90 days](#the-active-sequence-proposed) of design 3.0. The earlier milestones, issues and study steps keep their identifiers and now belong to a phase of that sequence. The [status page](docs/STATUS.md) records what is finished.

## Capability levels

These are proposed research milestones, not a standardized AGI scale or a release schedule. The offline examples illustrate fragments of the first levels. No level has been certified.

| Stage | Capability | Evidence needed |
|---|---|---|
| L0 | Structured memory | Reconstruct a decision after export and restore. |
| L1 | Learning from experience | Improve on held-out cases with the same budget. |
| L2 | Transfer | Independently reproduce a skill in a new project. |
| L3 | Composition | Solve a new goal that neither skill alone solves. |
| L4 | Causal prediction | Predict an intervention before seeing its outcome. |
| L5 | Planning | Complete a bounded multi-step goal and recover from a failed step. |
| L6 | Cross-domain transfer | Recognize a changed precondition in a previously unseen field. |
| L7 | Self-directed learning | Design a permitted experiment that discriminates between hypotheses. |
| L8 | Generality | Independent replication of efficient skill acquisition across unfamiliar domains, with open criticism of the criteria. |

## The active sequence (proposed)

The days, roles and sizes are proposals for a small team. The clock has not started. Evidence decides when to advance, and a phase that fails its test is repaired or stopped, not skipped. The first milestone is a trustworthy trace from an input to an independently checked outcome, including a documented reason to stop.

| Phase and role | Deliverable | Decision evidence | Earlier work that belongs here |
|---|---|---|---|
| **Days 1–10** · evidence lead | Reconcile the existing records. Audit 100 records: 80 candidate coding examples and 20 independent controls. Freeze the first test. | Yield, permission, label agreement and reviewer time. A source with many answers but few checkable lessons is not worth expanding. | [Audit T20](docs/TASKS.md), blocked on a permitted source and a second labeller. [Replay #8](https://github.com/jalaljafari2009/NovoXpertAGI/issues/8), [mixed workloads #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2), [independent families #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9), evaluation steps 1 and 2 |
| **Days 11–25** · reader lead | A small control that shows whether the reader can learn to read software events at all. | Known positive cases and realistic development cases. Diagnose failures before scaling. Keep earlier thresholds unchanged. | [Reader boundary](docs/specifications/reader-port.md), done on this side. [Real reader T28](docs/TASKS.md) |
| **Days 26–40** · core team | A bounded domain reader, a first seed and the journal, only if the data supports them. One complete local check and a portable handoff. | Replay, revise and retract that check. Rebuild the seed without sealed families. | M0–M3, done. The world journal rehearsal, done on invented data. Evaluation steps 3 and 4 |
| **Days 41–55** · learning lead | Connect diagnosis, one authorized question, an independent check and rule induction. | Unanswerable questions and the regressions that new rules expose. Compare with updates disabled and with the best fixed rule. | M4. [Shorter probe #4](https://github.com/jalaljafari2009/NovoXpertAGI/issues/4), [evidence-based revision #7](https://github.com/jalaljafari2009/NovoXpertAGI/issues/7), [one question #5](https://github.com/jalaljafari2009/NovoXpertAGI/issues/5), evaluation steps 5 and 6 |
| **Days 56–70** · product team | Graph-driven dispatch in the CLI and the editor, with three local actions. | Offline, privacy, permission, resource and cancellation checks. | [Editor plan](docs/CLAUDE_VSCODE_PLAN.md) E1 to E4, evaluation step 7, the file exchange of M5 and step 8 |
| **Days 71–90** · independent reviewer | A blind donor and recipient study, an offline withdrawal and the founder exit exercise. | Compare with simple alternatives. Record what to ship, repair, repeat or retire. | [Transfer study](research/benchmarks/v3-transfer-v1/protocol.md). M6 and M7. [Paired intervals #6](https://github.com/jalaljafari2009/NovoXpertAGI/issues/6), [linked versus flat #3](https://github.com/jalaljafari2009/NovoXpertAGI/issues/3), evaluation step 9 |

**Exit from this first phase.** A user receives value without joining a network. A second participant can inspect a proposed lesson, test it locally and withdraw it. A maintainer can explain every decision and say which evidence is missing.

**What can move now.** The phases order the decisions, not the people. A contributor can take any `ready` row on the [task board](docs/TASKS.md) today. Work that needs a real reader, a seed or independent families waits for its phase.

## Engineering milestones

The [orchestration plan](docs/ORCHESTRATION_PLAN.md) holds the detailed dependencies and acceptance tests. A demonstration cannot advance a capability level on its own.

| Gate | What must work |
|---|---|
| M0, local demonstration | Reproduce the ten examples with native and fixed planners. |
| M1–M2, private memory and planning | Reconstruct a historical decision after restart and discover a new route when one capability changes. |
| M3–M4, useful bounded work | Explain a stop or verify a local coding task on an invented fixture. Test the effect of learning from a scoped failure. |
| M5–M6, voluntary exchange | Review a claim on a second independent node and measure the benefit of links under matched budgets. |
| M7, adoption | Retain a simpler default if the stronger comparison wins. Make optional integrations removable. |

## Stop decisions

If the fixed or no-update policy matches or beats the learned schedule, retain the simpler policy and report the negative result. If links fail to improve on the same flat collection within the registered budget and quality limits, defer making graph-based routing the default. If ERGT reads no better than a matched reader without geometry, the design has to change. If uncertainty prevents a decision, report it and collect new families. Stop any exchange immediately on unauthorized disclosure. Claims about reduced model use require the separate [independence pilot](research/benchmarks/README.md).

The [evaluation roadmap](docs/CLAUDE_ROADMAP.md) gives the detail of evaluation steps 1 to 9. The [paired skill audit](research/experiments/skill-transfer/skill-effect-audit/README.md) is a reproducible starting point on public synthetic tasks. The [engineering review](docs/INTEGRATION_REVIEW.md) and [strategy](docs/STRATEGY.md) explain the reasons.

## Integration gates for a shared pilot

1. Agree on a versioned evidence format and pin a held-out benchmark.
2. Reproduce a prediction and counterexample across two independent implementations.
3. Disconnect the primary mirror, preserve local work, and measure the effect of stale records.
4. Run the voluntary paired pilot before widening the domain.

## After the first successful transfer

Bulk training, hardware purchases and a public network stay deferred until then. The next questions are whether a second domain works with a different verifier, whether the system can find a condition outside its vocabulary and whether more independent contributors add value after verification costs. See the [research agenda](RESEARCH.md).
