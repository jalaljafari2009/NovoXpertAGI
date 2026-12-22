# A roadmap measured in capabilities

[Research](RESEARCH.md) · [Pilot](research/benchmarks/README.md) · [Worktrees](docs/worktrees.md)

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

## Engineering sequence

Follow the [orchestration plan](docs/ORCHESTRATION_PLAN.md) for engineering dependencies. The study below has a separate clock. A demonstration cannot advance a research milestone on its own.

| Gate | What must work |
|---|---|
| M0, local demonstration | Reproduce the ten examples with native and fixed planners. |
| M1–M2, private memory and planning | Reconstruct a historical decision after restart and discover a new route when one capability changes. |
| M3–M4, useful bounded work | Explain a stop or verify a local coding task on an invented fixture. Test the effect of learning from a scoped failure. |
| M5–M6, voluntary exchange | Review a claim on a second independent node and measure the benefit of links under matched budgets. |
| M7, adoption | Retain a simpler default if the stronger comparison wins. Make optional integrations removable. |

## Proposed 90-day experiment

Read the [evaluation roadmap for Claude](docs/CLAUDE_ROADMAP.md), [engineering review](docs/INTEGRATION_REVIEW.md) and [strategy](docs/STRATEGY.md). The [paired skill audit](research/experiments/skill-transfer/skill-effect-audit/README.md) is a reproducible starting point. It uses public synthetic tasks. A new evaluation still requires held-out families.

| Time | Deliverable and tracking issues | Decision evidence |
|---|---|---|
| Days 1–30 | [Reproduce the replay #8](https://github.com/jalaljafari2009/NovoXpertAGI/issues/8), [freeze mixed workloads #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2) and [collect independent families #9](https://github.com/jalaljafari2009/NovoXpertAGI/issues/9). [Register the graph mechanism #3](https://github.com/jalaljafari2009/NovoXpertAGI/issues/3) before running it. | Committed manifests, split checks, caps and scoring. Reproduce personal, full shared and fixed probe baselines. Keep final cases sealed. |
| Days 31–60 | [Shorter fixed probe #4](https://github.com/jalaljafari2009/NovoXpertAGI/issues/4) and [evidence-based revision #7](https://github.com/jalaljafari2009/NovoXpertAGI/issues/7). Record a prediction, compare an intervention with its control, preserve a counterexample and revise one scoped decision. | Replay the original and revised decisions on a fresh case. Compare with no updates and the strongest fixed schedule chosen on development data. |
| Days 61–90 | [One question within budget #5](https://github.com/jalaljafari2009/NovoXpertAGI/issues/5), [paired intervals #6](https://github.com/jalaljafari2009/NovoXpertAGI/issues/6) and [linked versus flat #3](https://github.com/jalaljafari2009/NovoXpertAGI/issues/3). | Freeze routing and charge lookups, traversal and questions. Publish family-level gains, losses, abstentions, both error rates and total cost on two independent suites. |

**Stop decision.** If the fixed or no-update policy matches or beats the learned schedule, retain the simpler policy and report the negative result. If links fail to improve on the same flat collection within the registered budget and quality limits, defer making graph-based routing the default. If uncertainty prevents a decision, report it and collect new families. Stop any exchange immediately on unauthorized disclosure. Claims about reduced model use require the separate [independence pilot](research/benchmarks/README.md).

## Integration gates for a shared pilot

1. Agree on a versioned evidence format and pin a held-out benchmark.
2. Reproduce a prediction and counterexample across two independent implementations.
3. Disconnect the primary mirror, preserve local work, and measure the effect of stale records.
4. Run the voluntary paired pilot before widening the domain.
