# Research agenda

[Paper](research/papers/architecture.md) · [Roadmap](ROADMAP.md) · [Pilot](research/benchmarks/README.md) · [Data](research/datasets/README.md)

Can independently owned world models learn from shared, tested experience and solve unfamiliar problems using less outside assistance? The [roadmap](ROADMAP.md) sets out proposed capability levels. Here is how contributors can challenge the assumptions behind them.

| Question | Test that could expose a limitation |
|---|---|
| Does a graph improve the next decision? | Hold the information fixed. Compare a flexible flat selector, a fixed schedule and the planner with and without experience updates. Charge planning and measure verified completions. |

| Do skills transfer across projects? | Exclude related repositories and equivalent examples. Check whether a simple answer cache performs just as well. |
| Can a node revise a causal claim? | Predict a result before running the [retry trial](core/world-model/trial.py). Change the key assignment and see whether the original explanation still holds. |
| Does composition help? | Disable composition while retaining the same primitives and search budget. Include unrelated tasks. |
| Can communities remain independent? | Disconnect the largest mirror. Rebuild a node from another copy and test a locally disputed rule. |
| Does reuse conserve resources? | Include failed searches, review time, distribution and the cost of acquiring skills in the comparison. |

For each study, declare the prediction, scope, comparison, budget and failure criterion in advance. Report negative results and uncertainties. A useful first [contribution](CONTRIBUTING.md) is a synthetic case that breaks a published claim.

The [catalogue cases](research/experiments/orchestration/README.md) isolate a new reader and a scoped objection. The [engineering plan](docs/ORCHESTRATION_PLAN.md) defines the stronger comparison on unseen families. The current cases cannot establish that links improve learning.
