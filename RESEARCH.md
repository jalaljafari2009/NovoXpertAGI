# Research agenda

[Design 3.0](docs/DESIGN_3.md) · [Transfer study](research/benchmarks/v3-transfer-v1/protocol.md) · [Papers](research/papers/README.md) · [Roadmap](ROADMAP.md) · [Pilot](research/benchmarks/README.md) · [Data](research/datasets/README.md)

**Can one person's tested failure help a stranger solve an unfamiliar problem, offline and without a live teacher?** Design 3.0 proposes a mechanism: a reader builds the geometry of each observation, a world model keeps the evidence, and the system learns by testing rival explanations. Here is how contributors can challenge each part.

| Question | Test that could expose a limitation |
|---|---|
| Does geometric reading help? | Give the same raw input and solver to the ERGT reader, a matched reader without geometry and a matched conventional reader. |
| Does a graph improve the next decision? | Hold the information fixed. Compare a flexible flat selector, a fixed schedule and the planner with and without experience updates. Charge planning and measure verified completions. |
| Can a node induce a rule? | Allow at most one contrast or observation from a teacher. Withhold a boundary case. Score a rule that a teacher supplied or a table restored as a separate, weaker result. |
| Do lessons transfer across projects? | Exclude related repositories and equivalent examples. Check whether an ordinary test, a simple typed rule or an answer cache performs just as well. Repeat after withdrawing the lesson. |
| Can a node revise a causal claim? | Predict a result before running the [retry trial](core/world-model/trial.py). Change the key assignment and see whether the original explanation still holds. |
| Does composition help? | Disable composition while retaining the same primitives and search budget. Include unrelated tasks. |
| Can communities remain independent? | Disconnect the founder's services and the largest mirror. Rebuild a node from another copy, test a locally disputed rule and process a withdrawal. |
| Does reuse conserve resources? | Include failed searches, review time, distribution and the cost of acquiring skills in the comparison. |

For each study, declare the prediction, scope, comparison, budget and failure criterion in advance. Report negative results and uncertainties. Keep unanswered tasks in the denominator. A useful first [contribution](CONTRIBUTING.md) is a synthetic case that breaks a published claim.

## What is answered so far

None of these questions has a held-out answer. The [transfer study](research/benchmarks/v3-transfer-v1/protocol.md) has a frozen design and no data. The [catalogue cases](research/experiments/orchestration/README.md) isolate a new reader and a scoped objection, and cannot establish that links improve learning. The [skill-transfer lab](research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md) shows gains and losses from sharing on planted synthetic tasks, without a language model. The [status page](docs/STATUS.md) lists every measurement with its limit.

## Later questions

These wait for a first replicated transfer. Can evidence update the geometry itself, reversibly, and improve readings on unseen input? Can the system propose a concept its schema lacks, with an observable test? Do skills compose in a second domain with a different verifier? Do more independent contributors help after verification costs?
