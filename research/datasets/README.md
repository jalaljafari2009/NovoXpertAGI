# Data provenance and splits

[Research](../../RESEARCH.md) · [Pilot](../benchmarks/README.md) · [Roadmap](../../ROADMAP.md) · [Privacy](../../PRIVACY.md)

The included fixtures are invented and reproducible offline. They contain no user histories. Use them for regression checks and teaching. Public answers make them unsuitable for a blind evaluation of new systems.

| Source | Construction and scope |
|---|---|
| [Retry trial](../../core/world-model/trial.py) | Five hand-written traces. The receiver sees a delivery key and item. Only the evaluator sees the logical identity. |
| [Author](../experiments/skill-transfer/examples/author.json), [peer](../experiments/skill-transfer/examples/peer.json), [boundary](../experiments/skill-transfer/examples/boundary.json) | Text fixtures for learning, checking and challenging a proposed transformation. |
| [Transfer generator](../experiments/skill-transfer/lab/fixtures.py) | Six simulated contributors and one recipient. Thirty designed combinations, 30 unrelated tasks seeded with 37 and six unsupported tasks. Four visible pairs guide search. Sixteen further inputs grade the first match. |

For a fresh study, group forks, near duplicates and shared templates before splitting by repository family and time. Reserve independent families for final evaluation. Exclude future revisions and held-out labels from extraction, tuning and ranking. Keep a private split manifest with versions, seeds and exclusions. Report variants separately from the [reference trials](../experiments/skill-transfer/lab/results/trials.csv).

Publish only material you have permission to share. Document origin, license, scope and limitations. Keep private measurements, conversations, credentials and project files outside submissions.
