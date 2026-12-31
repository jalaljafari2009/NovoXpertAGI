# Papers and design editions

[Overview](../../README.md) · [Design 3.0](../../docs/DESIGN_3.md) · [What is built](../../docs/V3.md)

**For the current design, read [Design 3.0](../../docs/DESIGN_3.md).** The papers in this folder came first. They explain why the project exists and what was tested at the time, and they do not describe every later decision.

| Document | What it is | How it changes |
|---|---|---|
| [Distributed Collective Intelligence, second edition](distributed-collective-intelligence-2nd-edition.pdf) and its [TeX source](distributed-collective-intelligence-2nd-edition.tex) | **The newest and most complete text**, 31 December 2026, 126 pages. The whole first edition, unchanged, and a new part of 24 pages, sections 55 to 63: two ways of not knowing, three kinds of question, when two histories count as the same, how an answer may change the way the problem is built, what an experience is, and what would refute this. The new examples are small and invented, and their working notes are not public yet. Not peer reviewed. | A new edition is a separate file. |
| [First edition](distributed-collective-intelligence.pdf) and its [TeX source](distributed-collective-intelligence.tex) | 28 December 2026, about 100 pages. One document from the first word of an input to a decision, a question, a learned rule and its withdrawal. It opens with a summary for every reader, gives the formulas of ERGT and of the brain with their place in the code, reports the results up to Brain 01.9 and lists what would refute our claim. Not peer reviewed. *Corrected on 31 December 2026:* some sentences promised more of the trace than `ask` shows. No number changed. | A new edition is a separate file. |
| [Position paper](global-brain.md) and its [PDF](global-brain-preprint.pdf) | *Building a Global Brain with NovoXpertAGI*, first edition, 21 December 2026. The public argument, with one exploratory offline study. Not peer reviewed. | It stays byte for byte as published. A correction or a new edition is a separate file. |
| [Figure 1](figures/figure-1-network.png), [figure 2](figures/figure-2-counterexample.png) and [figure 3](figures/figure-3-pass-rate.png) | The three figures of that first edition. | They stay unchanged with the paper, so they show the earlier design. |
| [Technical paper](architecture.md) | The architecture proposal and preliminary experiments, December 2026. | It is the technical companion to the position paper. Where it differs from Design 3.0, follow Design 3.0. |
| [Design 3.0](../../docs/DESIGN_3.md) | The current design, with its own figures. | It is revised as decisions change. The [status of each part](../../docs/V3.md) says what runs today and what is proposed. |

## Printable copy of the current design

Read the [PDF of Design 3.0](../../docs/NovoXpertAGI-design-3.pdf). It is generated from the Markdown page, so the Markdown is the source to edit. The current PDF was built before 28 December 2026 and still describes ERGT as private; the Markdown is up to date. With Chrome or Edge installed, build it offline from the repository root:

```sh
python -B scripts/docs/build_design_pdf.py
```

## Citing

Cite the edition you read, with its date. The article *Distributed Collective Intelligence*, its PDF and its TeX source, is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The code of this repository is under the [MIT license](../../LICENSE). The [text for a DOI](zenodo-entry.md) is prepared, and nothing is registered yet. The [migration record](../../docs/MIGRATION.md) explains how to resolve a conflict between an earlier paper and the active plan.
