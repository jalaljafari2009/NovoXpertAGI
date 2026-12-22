# Offline exchange and bounded search

[NovoXpertAGI](../../../README.md) · [Format](../../../docs/specifications/README.md) · [Two-peer guide](docs/exchange.md) · [Lab](lab/README.md)

Adapted from the earlier Open Skill Graph demonstration. Its [MIT notice](LICENSE) stays with this subtree. The two independent experiments here do not implement the planned network.

From the NovoXpertAGI root, run the following commands. Use Python 3.10+ with SQLite.

```sh
cd research/experiments/skill-transfer
python -B graph.py demo
python -B -m unittest discover -s tests -v
```

The demo keeps two graphs in memory. A peer challenges a recipe that erases a meaningful space. The author tests the claim independently using a new input. The [walkthrough](docs/exchange.md) explains how to write and inspect a packet without sending it. The [separate lab](lab/README.md) measures how useful and irrelevant skills affect a search budget.

## Related experiment

This experiment retains its original bundle format and evaluation tasks. The [local orchestration demonstration](../orchestration/README.md) tests how a scoped objection affects the choice of a worker. Its action units cannot be compared with the operation counts in this study. See the [migration record](../../../docs/MIGRATION.md).
