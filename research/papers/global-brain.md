# Building a Global Brain with NovoXpertAGI

[PDF version](global-brain-preprint.pdf) · [Project overview](../../README.md) · [Technical paper](architecture.md) · [Strategy review](../../docs/STRATEGY.md) · [Replay of the experiment](../experiments/skill-transfer/lab/STRATEGY_REPLAY.md)

**A distributed knowledge graph for human freedom and collective intelligence**

Jalal Jafari, CEO of NovoXpert

*Position paper and research preprint, 21 December 2026*

## Abstract

When you pay for AI tokens, you also invest time, expertise and judgment in turning an answer into something that works. The value you create should stay with you. Sharing it should be your choice. NovoXpertAGI is an open-source effort to build a global, distributed knowledge graph in which people can keep what they learn and help others avoid paying to rediscover it. A personal node would preserve questions, corrections, tests and reusable skills. Its owner could publish a selected result, receive independent evidence and keep working offline. Our goal is to protect freedom of inquiry by making access to shared knowledge independent of any single language model provider or owner of large GPU clusters. An offline study illustrates both the benefits and costs of skill reuse. We invite people worldwide to contribute examples, translations, experiments and counterexamples, and to test whether collective learning can reduce dependence on paid inference without sacrificing capability.

**Keywords.** Collective intelligence, distributed knowledge graphs, human agency, knowledge ownership, AI

## 1. You paid for the search. Who keeps the discovery?

You ask a language model a question. The first answer is plausible. You spend more tokens explaining why it fails, try a second approach and finally write a test that reveals the missing condition. The service counts the tokens. Who keeps the knowledge that made the last answer better than the first?

Consider a librarian who asks an assistant to clean a spreadsheet. The assistant changes 007 to 7. A search for the exact catalogue code now fails. The librarian recognizes that the digits identify a book. A programmer turns that insight into a test. Both have created something worth keeping long after the conversation ends.

With the librarian’s permission, two invented examples could teach a second library when a leading zero matters. Its staff might find an exception and share it back. The first librarian now benefits from work done elsewhere. Neither team needs to publish its catalogue or pay to repeat the entire exchange.

This is the global brain we want to build together. Its memory would live across computers that people control. Its users could keep a discovery, challenge a rule, change providers and still use what they learned. Anyone should be able to benefit from public knowledge, including people who cannot afford tokens or a GPU. We invite you to help build it.

<https://github.com/jalaljafari2009/NovoXpertAGI>

## 2. How a distributed brain would work

The smallest useful unit is a personal node that works offline. A person keeps a graph of what they are trying to do, what they have observed, what they expect to happen and where an earlier decision failed. Local-first software provides a precedent for keeping useful copies under the user’s control. [[1]](#ref-1) NovoXpertAGI would extend that control to the reasoning behind a result.

### The personal graph directs the agents

A local planner reads the goal, current state and permissions. It can ask a language model for a hypothesis, ask a person about an ambiguous field or delegate a bounded test to a software agent. Before the test, it records a prediction and what would count against it. Afterwards, it links the observed result to that prediction. The next decision can use the record even if the original agent is unavailable.

![Two private graphs publish to two local collections that share one claim ID, "Keep 007", with an optional reply carrying new evidence.](figures/figure-1-network.png)

*Figure 1.* Proposed network. Personal nodes keep private histories. Independently operated collections exchange only approved records. A shared reference lets a second community attach new evidence without changing the first community’s copy.

### The global graph grows where local collections overlap

A library association might maintain a collection of cataloguing rules. A group of educators might maintain another for school records. Both could refer to the same example about leading zeros. Anyone following that reference could find two sets of evidence and the conditions under which each applies. No participant needs a copy of the entire graph.

Wikidata illustrates how many contributors can maintain structured knowledge together. [[2]](#ref-2) Here, independent collections would also carry predictions, tests and objections. The design borrows the distinction between an artifact, the activity that produced it and the people responsible for it from the PROV data model. [[3]](#ref-3) A mirror that copies one report a hundred times still provides one observation.

## 3. What it means to own knowledge

For NovoXpertAGI, ownership has a practical test. If the project’s maintainers disappeared tomorrow, could a person still open their records, inspect a recommendation, change the rule and use it with another agent? A downloadable transcript alone would leave too much of that work unfinished.

### A correction that travels without the catalogue

Suppose the librarian authorizes the release of two synthetic examples. A stock count written as 007 can be displayed as 7. A catalogue identifier written as 007 must remain 007 in a system that compares exact strings. A second library may use a different convention. Its observation should narrow the rule to the relevant context and preserve the first library’s evidence.

![A proposal to remove leading zeros is supported for stock counts and contradicted for catalogue codes, leading to the next decision: ask whether the field is a quantity or an identifier.](figures/figure-2-counterexample.png)

*Figure 2.* An illustrative claim revised by a counterexample. The graph keeps the original proposal and records why the revised rule depends on the purpose of the field. The example uses invented data.

### Three decisions remain with the person

**What to disclose.** Questions, project files and traces stay local by default. The owner reviews the exact record, attribution, reuse terms and destination before publishing. Share only material you have the right to release. You can contribute a test you wrote without donating your project. Check the reuse terms of any third-party content before including it. Public copies may persist after you stop sharing.

**What to believe.** Freedom of thought includes the right to keep an untested hypothesis, compare disagreeing reports or reject a community ranking. A successful test supports a claim only under the conditions tested. A minority language community can keep a distinction that a larger collection overlooks.

**What may run.** Receiving a claim gives an agent no permission to install software, read local files or send information elsewhere. A local policy sets the allowed actions and resource budget. A person can change models, refuse an update or take a working copy to another community.

## 4. What can sharing save the next person?

An answer can be cheap to generate and expensive to get right. A user may spend thousands of tokens and an afternoon testing alternatives. The result worth keeping may be a rule, the case that breaks it and a test. Research on agent workflow memory explores how earlier routines can guide later tasks. [[4]](#ref-4) Our question is whether the benefit can travel across people and model providers.

### Ten people, one recurring problem

Suppose ten people independently solve equivalent tasks using the same model and tokenizer. Each uses 8,000 input and output tokens. Now suppose one person publishes a checked method, and each of the next nine needs only 1,000 tokens to adapt it. Assume that preparing the shared example needs no additional model calls and that all ten results meet the same quality standard.

| Illustrative workflow | First person | Next nine people | Total tokens |
|---|---:|---:|---:|
| Repeat the search | 8,000 | 9 × 8,000 | 80,000 |
| Share and adapt | 8,000 | 9 × 1,000 | 17,000 |

*Table 1.* A hypothetical example, separate from the experiment. Reuse avoids 63,000 tokens under these assumptions. Actual bills depend on token pricing, model choice and other costs.

The first person’s bill has already been paid. Their return comes when others test the contribution, credit its source, correct it and publish improvements they can use. The network becomes more valuable when knowledge travels in both directions. A participant can also keep a discovery private and reuse it personally.

### What an ordinary computer can do

A laptop can run a test, verify a prediction and record why a method failed. Volunteer computing projects such as BOINC show how independent machines can contribute to shared scientific work. [[5]](#ref-5) NovoXpertAGI would also let people contribute results from tasks they already needed to perform. The graph could then help another user complete a familiar task without consulting the original model.

### Where the ambition meets a limit

The aim is to prevent a monopoly on access to accumulated knowledge. Open formats, independent copies and local execution would let a community retain useful skills even if a provider withdrew access. Capturing a model’s answer does not recover its weights. New problems may still need powerful models or GPU clusters. The economic test must count verification, storage, failed attempts and human time alongside tokens.

## 5. An early experiment on ordinary hardware

The first question we can test is modest. Can experience from other people help a program solve a new problem with the same search budget? Work on the cost of using learned rules and on learning reusable program libraries motivates this comparison. [[6]](#ref-6) [[7]](#ref-7) The prototype uses a flat skill library. The proposed global graph and its governance are still research questions.

### What ran

One process simulated six contributors and a recipient. A skill was a sequence of three text operations found in at least two distinct successful programs. The recipient’s skill collapses whitespace, folds letter case and replaces spaces with hyphens. The shared library contains that skill and five others. Both searches use the same 14 primitive operations.

Each of 364 synthetic tasks placed a known skill between two other operations. A breadth-first search tried to match four visible examples. A returned program had to pass 16 additional examples. Trying a three-step skill cost three units. Each policy had 1,500 units per task. The library changed which programs the solver could reach before the budget ran out.

![Pass rate by task family: all 364 follow-up tasks 14.0% personal vs 28.8% shared; familiar triple 88.7% vs 32.1%; other five triples 1.3% vs 28.3%.](figures/figure-3-pass-rate.png)

*Figure 3.* Correct programs at the same operation cap. The grouping by familiar skill was examined after the experiment. Only the evaluator knew the family of each task.

### Why the individual result matters

The shared library gained 85 solutions and lost 31, a net gain of 54. All 31 losses were unanswered tasks. Thirty occurred in the family the recipient knew best. The comparison illustrates why an evaluation of negative transfer needs a personal baseline. [[8]](#ref-8) An average gain gives a community a reason to offer a skill. A user’s own result gives that person a reason to adopt or decline it.

Coverage matters too. [[9]](#ref-9) Shared search returned 135 programs, of which 30 failed the additional examples. The study used no language model or GPU. It cannot establish savings relative to a model-based workflow, reliable privacy or an advantage for graph reasoning. The companion archive includes the full workloads and diagnostics.

## 6. An open invitation to the world

We invite people in every language and discipline to help decide what this collective intelligence learns. The project needs people who can spot a missing assumption as much as people who can write a faster algorithm. A small case that changes someone else’s decision is a meaningful contribution.

### Bring one example from your world

Teachers, translators and domain experts can describe a case in their own language where a plausible answer changes meaning. Give two invented examples and explain the difference. Someone in a small language community may recognize a problem long before a large benchmark captures it.

Developers can turn a rule into a test, preserve a failure or write an adapter that lets someone switch tools. Researchers can reproduce a result with a new workload and report where it breaks. A person with an ordinary laptop can rerun an existing experiment and record the result. No one needs to donate computing time or publish private code to benefit from the project.

Libraries, universities and community groups can help design independent collections, translate the contribution guide and test whether a group can leave one host and continue elsewhere. We welcome criticism of the architecture, including evidence that a simpler design would serve people better.

### A first contribution you can make today

Open an issue with one result worth saving from a question that cost you time or tokens. Describe the problem in your own words, what worked, what failed and how a stranger could test it. If you measured tokens or time, report the original effort and the cost of reuse. Add your preferred credit. Leave out private prompts, credentials and customer data. An invented example in plain language is enough.

<https://github.com/jalaljafari2009/NovoXpertAGI>

[Start a discussion or report a counterexample](https://github.com/jalaljafari2009/NovoXpertAGI/issues)

[Read the contribution guide and submit a test](../../CONTRIBUTING.md)

### What we owe each other

The project code is open source under the MIT License. The wider commitment is to credit the person who noticed the problem, the person who tested it and the person who found its limits. A community should be able to benefit even if it cannot afford a model subscription, a GPU or a permanent connection. Help us build a system that can keep that promise.

## 7. How to hold the project to its promise

Ask another community to design its own test. Compare a personal baseline, a flat shared library and a graph containing the same skills and evidence. Keep budgets equal and charge for retrieval, verification and learning. Report gains and losses for each community. If the graph adds no value, keep the simpler method.

Then disconnect the default registry and remove the original model provider. Can people still inspect, contest, export and revise a claim? On fresh tasks, compare model calls, tokens, spending and human time at matched quality. Count the first contributor’s work as well as the recipient’s. More unanswered questions cannot count as independence.

### Reproducibility and disclosures

Extract NovoXpertAGI-replication.zip and run python -B reproduce.py in its top directory. The archive includes the generator, synthetic fixtures, results, license and diagnostic analyses. The reference run used CPython 3.12.16 on Linux. The offline replay needs no account, model or GPU.

> **Reproducing Section 5 in this repository.** The companion archive named above is distributed separately. The same workloads and results are committed here and reproduce byte for byte offline: run `python -B research/experiments/skill-transfer/lab/strategy_replay.py --check` from the repository root. The method, the per-family breakdown in Figure 3 and the budget diagnostics are documented in [STRATEGY_REPLAY.md](../experiments/skill-transfer/lab/STRATEGY_REPLAY.md).


<sub>Jalal Jafari is CEO of NovoXpert and proposes NovoXpertAGI. This position paper and exploratory study have not undergone peer review. Generative AI assisted with research, code, analysis, writing and figures. The experimental solver used no language model. Decentralized artificial general intelligence is a long-term aspiration of the project.</sub>

<https://github.com/jalaljafari2009/NovoXpertAGI>

## References

1. <a id="ref-1"></a>Martin Kleppmann, Adam Wiggins, Peter van Hardenberg, and Mark McGranaghan. "Local-First Software: You Own Your Data, in Spite of the Cloud." *Onward!* (2019), 154–178.
2. <a id="ref-2"></a>Denny Vrandečić and Markus Krötzsch. "Wikidata: A Free Collaborative Knowledgebase." *Communications of the ACM* 57, no. 10 (2014), 78–85.
3. <a id="ref-3"></a>World Wide Web Consortium. "PROV-O: The PROV Ontology." W3C Recommendation, April 30, 2013, sec. 3.1.
4. <a id="ref-4"></a>Zora Zhiruo Wang, Jiayuan Mao, Daniel Fried, and Graham Neubig. "Agent Workflow Memory." *ICML*, PMLR 267 (2025), 63897–63911.
5. <a id="ref-5"></a>David P. Anderson. "BOINC: A Platform for Volunteer Computing." *Journal of Grid Computing* 18 (2020), 99–122.
6. <a id="ref-6"></a>Steven Minton. "Quantitative Results Concerning the Utility of Explanation-Based Learning." *Artificial Intelligence* 42, nos. 2–3 (1990), 363–391.
7. <a id="ref-7"></a>Kevin Ellis et al. "DreamCoder: Bootstrapping Inductive Program Synthesis with Wake-Sleep Library Learning." *PLDI* (2021), 835–850.
8. <a id="ref-8"></a>Zirui Wang, Zihang Dai, Barnabás Póczos, and Jaime Carbonell. "Characterizing and Avoiding Negative Transfer." *CVPR* (2019), 11293–11302.
9. <a id="ref-9"></a>Yonatan Geifman and Ran El-Yaniv. "Selective Classification for Deep Neural Networks." *Advances in Neural Information Processing Systems* 30 (2017).
