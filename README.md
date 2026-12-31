# NovoXpertAGI

[![checks](https://github.com/jalaljafari2009/NovoXpertAGI/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/jalaljafari2009/NovoXpertAGI/actions/workflows/checks.yml) [![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#start-with-an-ordinary-computer) [![discussions](https://img.shields.io/badge/discussions-open-brightgreen.svg)](https://github.com/jalaljafari2009/NovoXpertAGI/discussions)

## Building general intelligence together, for everyone

**NovoXpertAGI is an open effort to build distributed artificial general intelligence (AGI).** We invite individuals, companies, universities and public institutions to help turn a discovery made anywhere into a capability people can use everywhere.

**Our goal is freedom.** Every community should be free to use the system, question its conclusions, improve it and run it independently. That freedom should last even if a provider changes course or our own team steps away.

> **What if the next leap in AI came from a million people discovering what our machines missed?**
>
> One person finds an exception. A second turns it into a test. A third combines it with a discovery from another field. Together they solve a problem none could solve alone. We want that new ability to reach even the people who could never afford the original search.

**We want intelligence to grow faster than its demand for electricity.** If a thousand teams need the same discovery, could one hard search and a thousand inexpensive local checks do the job? We aim to reduce GPU hours, electricity use and dependence on any single provider while expanding what people can do on ordinary computers.

[Research paper](research/papers/distributed-collective-intelligence-2nd-edition.pdf) · [Architecture](#quantum-superposition-and-collective-intelligence) · [Experimental evidence](#what-the-brain-can-already-do) · [Business case](#what-is-one-discovery-worth-to-a-thousand-teams) · [Run locally](#start-with-an-ordinary-computer) · [Partner with us](#an-open-invitation-to-humanity)

## Quantum superposition and collective intelligence

**Let the answer collapse. Keep the cause open.** Quantum superposition inspires a design principle we can implement on classical computers. Keep several possible worlds in play. Let the question, the evidence and the boundary conditions determine which answers remain possible.

A single answer can be right for several reasons. Those reasons may lead to different actions tomorrow. We want the system to preserve that distinction, choose a test that matters and learn from the result.

<p align="center"><a href="docs/assets/recursive-architecture.svg"><img src="docs/assets/recursive-architecture.svg" width="100%" alt="Design 3.0 connects twelve blocks. A proof leads to a prediction and an independent check. Evidence can reopen decisions, guide a causal intervention or lead to a peer review. Proposed loops revise the construction of worlds and the test policy."></a></p>

*01 · [Design 3.0](docs/DESIGN_3.md) connects [twelve architecture blocks](docs/architecture/README.md). The central path traces a decision. The left loop seeks new evidence. The right loop handles challenges and withdrawals. Dashed paths show proposed mechanisms. The solid paths bring together components exercised separately.*

**A first result on ordinary hardware.** In [one controlled study](#what-the-brain-can-already-do), eight observations and eight replies from a simulated teacher raised correct answers from **14 to 52 out of 80** on selected new family questions. The gain survived a restart on a CPU with the teacher off and the reader unchanged.

> **Read the paper · [Distributed Collective Intelligence](research/papers/distributed-collective-intelligence-2nd-edition.pdf)**
>
> Follow one input from its first token to a decision, an experiment and a lesson that can be withdrawn. The first two pages introduce the idea for a general audience. The technical sections connect the equations to code, tests and research records. The second edition adds how a brain can tell “I cannot choose yet” from “my list of possibilities is wrong”, which question helps in each case, and what makes an experience worth keeping. [PDF](research/papers/distributed-collective-intelligence-2nd-edition.pdf) · [TeX source](research/papers/distributed-collective-intelligence-2nd-edition.tex)

## What is one discovery worth to a thousand teams?

The expensive part of solving a problem is often finding the one exception nobody thought to test. Once somebody finds it, the next team may need only a small, local experiment. **The difference between the cost of discovery and the cost of verification is the business opportunity.**

**Our first market to test is software verification.** If a discovery in one project can prevent the same class of failure across a company's products, there is a case for paying for private deployment, integration with existing tests and independent verification. The [open architecture](VISION.md) would let a customer change suppliers and keep working. We want to earn that business by demonstrating a measurable gain.

A regression test protects the codebase where you wrote it. **We want the insight that produced the test to protect the next codebase, too.** That insight includes the specific condition that made a fix necessary, the observation that established it and a way to check whether the same condition holds elsewhere.

An engineering team should keep the value of that work when an engineer moves on, a model changes or the organization switches providers. A partner who encounters a new boundary condition could return a stronger test to the original team. That return is one way collective intelligence could become more valuable to each participant as it grows.

### What would make this investment worthwhile?

- **More capability for the same budget.** Can a team solve more unfamiliar problems correctly with accumulated experience than with its current tools?
- **Less electricity for the same work.** Can local checks replace enough repeated inference to reduce total GPU hours and kilowatt-hours after accounting for verification and distribution?
- **Independence as we grow.** Can another organization rebuild the system, improve it and serve its community entirely on its own infrastructure?

Our [measurement plan](#what-would-count-as-progress) gives prospective partners a way to evaluate these questions on their own workloads.

## How the brain works

**Why wait for the next model?** A discovery made this morning should improve the next decision where it matters. We separate **the skill of reading** from **the knowledge gained**.

- **A compact reader is trained beforehand and then stays fixed.** The one in our language experiments has 5.1 million trained parameters.
- **Knowledge gained during use lives in a graph.** A checked lesson can count from the next decision on, without a training run.
- **The brain studies ran on ordinary server processors, without a GPU.** Training the [new open reader](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43) is separate and used a GPU.

[ERGT](https://github.com/jalaljafari2009/ERGT), **Executable Relational Geometry and Transport**, builds a directed geometry for each input. It measures how tokens can connect under eight views, proposes events and determines which relations can enter a proof. A proposed event can change the very distances from which it was read.

These eight views describe how information moves through the reader. A possible world is an account of events assembled from the resulting relations. Many accounts can share the same geometry. Which distinctions matter depends on the question we are trying to answer.

<p align="center"><a href="docs/assets/ergt-recurrence.svg"><img src="docs/assets/ergt-recurrence.svg" width="100%" alt="Ten research stages linked to equations and code. V2 feeds event proposals back into the current geometry. Memory can prompt a new question and supply rules to the next decision. A separate experiment tests its influence on a later reading."></a></p>

*02 · The ten stations follow the [paper’s formula index](research/papers/distributed-collective-intelligence-2nd-edition.tex). D and E describe individual components. Formula references such as B5 belong to the paper. Block numbers such as B05 belong to the architecture.*

### What returns, and when?

**Within one reading**, an event proposal can strengthen a directed edge in a permitted view. In the diagram, V2 carries that update from events back to geometry. G9 turns edge support into a length. Changing one edge can change the cost of a whole route through the graph.

**Between decisions**, the system retains evidence, claims, competing proofs and the conditions under which a rule can be used. The next input gets its own geometry. A supported rule can enter the solver again. B5 describes how the store changes while the trained reader stays fixed.

**Across people**, a lesson can travel as a claim with its scope and test. An owner can choose to share the lesson while keeping the original work private. The receiving team decides what counts as evidence in its own environment. Its reply may give the first team a reason to reopen a decision.

<details>
<summary><strong>Trace a decision from the equations to the implementation</strong></summary>

| Stage | What to inspect | Starting point |
|---|---|---|
| Tokens and fields | G0 identifies the input. G1, G11 and G12 evolve the state associated with each position. | [ERGT formula handbook](https://github.com/jalaljafari2009/ERGT/blob/main/docs/handbook/README.md) |
| Geometry and events | G2–G10 give directed observables and lengths. V1–V6 govern event proposals, feedback and admission. | [ERGT source](https://github.com/jalaljafari2009/ERGT) |
| Solving and tracing | D1–D4 and N0–N3 identify the appropriate solver. T1–T4 describe how to investigate alternatives. | [Reproduction work](https://github.com/jalaljafari2009/ERGT-R1) |
| Questions and rules | Q1–Q6 cover gaps, rivals and forecasts. L1–L3 cover selection and promotion. | [Graph reasoning](core/orchestration/composition.py) |
| Memory and reuse | B1–B5 and R1–R5 connect revisions to the evidence that authorized them. | [Reader bridge](adapters/readers/world_bridge.py) · [Journal](core/orchestration/world.py) |

The diagram uses shortened file names. Reader paths start under `src/ergt` in the ERGT repository. The local journal and graph solver live under `core/orchestration` here. The paper identifies the experimental implementation for each formula.

</details>

### Intelligence that learns how to learn

**What if a mistake could teach the system what to notice first next time?** If a reader merges two distinct events before it records their origins, a later proof may faithfully reproduce the consequences of that choice. We want the system to trace a surprising outcome back to the earliest distinction that could have changed it.

The question and the boundary conditions help construct the problem from the start. Changing the question from *what happened?* to *which intervention would change the outcome?* can make a different observation worth paying for. The observations already in memory may be identical.

The proposed controller separates three cases. A time limit or incomplete search leaves the question open.

| What the current explanations predict | What the next experiment should do |
|---|---|
| They agree on the answer | Settle that question and preserve competing causes. Before reusing the explanation, test a prediction they share. |
| They disagree | Select an affordable, permitted observation on which the rivals differ. |
| None fits a verified observation after a complete search | Check the source, measurement and version. Then revisit the units, connections, scope or rules that generated the candidate worlds. |

There is an important distinction between a boundary the system can discover and a choice that belongs to a person. It can test where a rule applies, infer a time window or request more evidence. **The owner defines success, authorizes access and controls the budget.**

The second learning problem is how to choose among those interventions. Our proposed test asks a controller to commit to its next observation and a prediction before seeing the outcome. We then compare its choices with a fixed strategy on unfamiliar tasks at the same cost. A useful method should improve decisions beyond the cases that inspired it.

<details>
<summary><strong>The next ERGT experiment · From the first connection to a verified decision</strong></summary>

**Our proposed test for ERGT.** Hold the reader weights, authorized evidence and total budget fixed. Try one name for two things and two names for one thing. Compare five runs on the same fresh cases.

1. Read without the lesson.
2. Retrieve the lesson after reading.
3. Use the lesson to arrange the evidence before reading, preserving event identity and order.
4. Use it to guide the first directed connection in ERGT.
5. Give an unrelated connection the same strength of guidance as a control.

Follow the same event from the **first changed connection** to an admitted fact, a proof and a decision. If the score changes and the link stays the same, record where the effect stopped. If a decision improves, undo just that change and predict what will happen on another case. Include prior successes in the test. On withdrawal, remove the dependent proof and preserve any independent proof. Early guidance must beat simple retrieval and survive these checks to justify the extra work.

A second comparison changes only the working question. Can the same evidence support an answer now while leaving a causal investigation open? Record what the system asks for, which observations it was allowed to obtain and how the result changes when that permission is removed.

</details>

## What the brain can already do

The results below come from controlled experiments on synthetic tasks. Each study isolates a capability. The [experiment records](research/records/README.md) and [row data](research/data/README.md) give the protocols, comparisons and scope.

| Capability | Evidence |
|---|---|
| [Learning without retraining](research/records/brain-01.5/NOTE.md) | **14 to 52 correct out of 80** on selected new family questions. Eight observations and eight simulated replies were followed by a restart. The reader weights stayed fixed. |
| [Reusing prior answers](research/records/learn02b/README.md) | The same 36 correct answers required **8 questions instead of 53** when the system could reuse what it had learned. |
| [Following evidence](https://github.com/jalaljafari2009/ERGT-R1) | When one edited fact had to change the answer, the answer changed in **all 485 cases**. The other 1,688 answers stayed the same. |
| [Knowing when to stay silent](https://github.com/jalaljafari2009/ERGT-R1) | When a link was cut out of a chain, the system abstained in **2,372 of 2,400** decisions. |
| [Following long chains](https://github.com/jalaljafari2009/ERGT-R1) | Trained on 2 to 8 steps, it solved **510 of 512** supported problems at 32 steps. |
| [Reproducing decisions](https://github.com/jalaljafari2009/ERGT-R1) | A second solver reproduced the decision and both costs in **2,304 of 2,304 replays**. |
| [Repairing a wrong lesson](research/records/brain-01.9/README.md) | With truthful replies, repair cut wrong answers after half-wrong lessons from **116 to 20**. |
| [Reversible memory](research/records/brain-01.5/NOTE.md) | In a separate store test, **48 of 48 branches** matched a clean rebuild. Independent support could keep a rule alive after a withdrawal. |
| [Recognizing a rival proof](tests/integration/test_doubt_beside_answer.py) | **16 integration tests passed**, including a check across **90 generated graphs**. The system can flag a held rule or combination that would turn an answer into a conflict. |
| [Portable knowledge](research/records/code-readers/transfer-01/README.md) | A lesson moved between two test workspaces without the original source code and could be recalled. |

**What changed in the learning study?** Of the 38 additional correct answers, 37 came from questions that had been open. One previously incorrect answer became correct. The study used a simulated teacher and episodes selected to contain a useful question. On 16 additional questions without the required support, the system abstained. [See the comparison](docs/assets/brain-transfer.png) · [Read the study](research/records/brain-01.5/NOTE.md).

### When an answer carries a doubt

The latest graph work separates two questions that matter in a technical review. *What does the accepted evidence support today? Which disputed rule would put that conclusion in doubt if its challenge were withdrawn?*

The graph can answer from an independent proof while displaying a warning about the alternative. Some rules matter only in combination. The tests lift challenges on a copy of the graph and check whether the predicted conflict appears. This gives an investigator a specific set of dependencies to examine while preserving the original record.

**Evidence can change at the source.** A person can challenge a rule, narrow the part that is justified or withdraw the observation on which it rests. Copies of one origin count once. A proof with independent evidence can remain available. The [rule lifecycle](docs/assets/brain-life.png) shows how a challenge leads to review, repair or withdrawal.

<details>
<summary><strong>How the graph reports a challenge</strong></summary>

In [T61](docs/specifications/reader-port.md#which-status-wins), `ask` and a completed `pursue` can return `held_disagrees` beside the answer. The `only_with` field identifies other rules needed for a joint conflict. The search examines paths up to four links long and tries up to 57 joint sets among the first six eligible remaining rules in alphabetical order.

The warning describes a dependency under the current graph. Determining whether a premise holds in the outside world calls for an independent observation.

</details>

## What we are testing now

| Research direction | Current work |
|---|---|
| **An open reader** | The [first of four planned runs](research/records/open-reader/README.md) trained on open data in about 96 minutes on a Tesla T4. The team is preparing the remaining runs and two held-out evaluation panels. |
| **Independent verification** | A [second checker](https://github.com/jalaljafari2009/NovoXpertAGI/issues/25) is being developed independently. The [comparison plan](research/checkers/compare/README.md) includes human review of 200 randomly sampled agreements. |
| **Trace completeness** | A [comparison on 6,000 cases](https://github.com/jalaljafari2009/NovoXpertAGI/pull/103) found 465 where the trace can name more supporting or blocking facts. It names them now, and every other part of the result stayed the same. [Tests](tests/unit/test_profile.py) remove individual facts to check their effect. |
| **Exchange between owners** | The [two-computer trial](https://github.com/jalaljafari2009/NovoXpertAGI/issues/66) covers a withdrawal arriving before its claim, an altered file and a restart. |
| **Operational independence** | A [network isolation test](tests/privacy/test_no_network.py) checks selected commands with network access blocked. The next target is an independently installed reader and a complete offline workflow. |

[Research findings](research/FINDINGS.md) · [Research agenda](RESEARCH.md) · [Roadmap](ROADMAP.md) · [Current tasks](docs/TASKS.md)

## From research to a working application

The [Design 3.0](docs/DESIGN_3.md) prototype runs locally. The research reader, the application and the editor have distinct roles. An input enters the journal as a proposal. The planner works backward from the goal and forward from the evidence to select one authorized action. After each observation, it plans again.

| Component | Available in the prototype |
|---|---|
| Reader interface | A [reader contract](docs/specifications/reader-port.md), a labelled test reader, a static code baseline and an adapter for a separately installed ERGT reader. The trained-reader studies concern language tasks. |
| World model | A [versioned journal](core/orchestration/world.py) records evidence, corrections and withdrawals. [Copies of withdrawn material](docs/specifications/evidence-and-flow.md#copies-on-hold) stay on hold pending owner review. |
| Planning | A [planner and dispatcher](core/orchestration/README.md) choose one permitted step. A goal can be followed within a question budget, with the reason for stopping recorded. |
| Learning | A person can teach a [provisional rule](docs/specifications/reader-port.md#provisional-and-confirmed). Independent support can confirm it. The owner can inspect or challenge it. |
| Initial knowledge | The command `install` adds a [first offline package](research/benchmarks/family-rules-1/README.md) of 38 provisional family rules. Each rule carries its scope and evidence. |
| Exchange | One [rule or withdrawal](docs/specifications/shared-rule.md) can travel in a file. Owners preview the exact content, approve the destination and decide what to accept. |

[Project status](docs/STATUS.md) connects the capabilities to their tests. [From research to the application](docs/RESEARCH_TO_PRODUCT.md) maps the experiments to the next engineering tasks.

### A private assistant for software teams

The [VS Code preview](applications/vscode/README.md) works on the file you choose. **Check My Fix** points out a possible change in behavior. **Remember This** saves a personal reminder for that file. **Continue Elsewhere** drafts a handoff for another session. The preview uses static checks and works offline.

Our goal is for a team to retain the reason a fix worked, the test that established it and the conditions that matter for reuse. That would let a future colleague ask whether a past discovery applies before spending another afternoon investigating the same class of failure. [Editor pilot plan](docs/CLAUDE_VSCODE_PLAN.md).

## Start with an ordinary computer

Use Python 3.10+ with SQLite support. The examples require only the standard library, with no account, network, model or GPU. [A test](tests/privacy/test_no_network.py) runs the main examples and commands with every network call refused.

```sh
python -B core/world-model/trial.py
python -B applications/cli/v3.py --help
```

The first command runs a paired intervention in a local SQLite database. Inspect how the outcome depends on whether event identities stay stable and distinct. The second displays the application commands. A separate [orchestration example](research/experiments/orchestration/README.md) shows how an available worker changes the plan.

To try a deliberate exchange, [follow the two-peer exercise](research/experiments/skill-transfer/docs/exchange.md). To check the whole project, run `python -B scripts/check.py` with Git installed.

<details>
<summary><strong>Local commands for evidence, goals and exchange</strong></summary>

These commands work on the local journal. None starts a reader or contacts anybody.

| Command | What it does |
|---|---|
| `confirm`, `teach` | A person confirms a relation or teaches a rule, on one named story |
| `ask` | Shows a derivation or names missing rules. It can flag a held rule that would create a conflict. The trace identifies the path used for the answer |
| `draft`, `pursue` | Prepares the one missing question, or follows a goal within a budget of questions |
| `challenge` | Puts a rule under doubt. It is held, and nothing is deleted |
| `withdraw`, `release` | Takes back a rule, or a story with everything that rests on it. `release` lets a held copy count again |
| `install` | Adds [a starting package](docs/specifications/reader-port.md#install-a-package-of-rules) whose rules can be challenged and withdrawn |
| `share`, `receive` | Previews, exports or [accepts one rule or its withdrawal](docs/specifications/shared-rule.md). The recipient chooses whether to accept it |

The `read` command uses a separate local installation of ERGT with trained weights. The [open reader effort](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43) is developing a reproducible training path.

</details>

## Three commitments to the public

### 1. Put people in control

A person's record of questions, decisions, experiments and discoveries may represent years of work. Their personal node should remain useful if they change a model, disconnect from the network or leave a service. The owner chooses what an agent may read, change or send. A team may keep its entire graph private.

### 2. Keep inquiry open to everyone

Good partnerships leave room for independent judgment. A team should be able to repeat an experiment offline, question a ranking, keep conflicting evidence and develop its own branch. That includes taking a different direction from the founders of NovoXpertAGI. Open formats, reproducible tests, independent mirrors and replaceable components make that freedom practical.

### 3. Make accumulated knowledge a public benefit

A contribution can be a question with an overlooked constraint, a human correction, a tested method, a translation or an example of failure. We want a small community to benefit from a discovery made elsewhere and to correct a rule that ignores its experience. Contributions should carry their origin, scope and reuse terms. Participation in the public graph, external model use and donation of compute must be separate choices.

## A personal node and a global graph

A personal node is useful to its owner even when it works alone. A global graph could emerge wherever owners choose to exchange claims that others can reproduce. Each participant would keep a local history, an independent view of public knowledge and the peer lessons they choose to trust.

<p align="center"><a href="research/papers/distributed-collective-intelligence-2nd-edition.pdf"><img src="docs/assets/hero.png" width="100%" alt="NovoXpertAGI. Intelligence that grows while it works. It learns from one checked experience. It doubts, asks and corrects itself. It can give knowledge back. The picture shows a brain made of a graph: checked lessons arrive from three people, one node holds a question, one rule has been withdrawn."></a></p>

*The collective vision. People contribute a checked observation, a question or a correction. Each site decides what it can use and which evidence to retain.*

Three decisions remain with each person. What may leave my device? Which claims do I accept? What may run here? A received claim carries no authority to install software, inspect a file or send data. The [network design](docs/assets/personal-node-and-network.svg) shows how local checks and voluntary exchange fit together.

**What could a community give back?** An observation that separates two explanations, a test that catches a boundary condition, or a narrower rule that works in a different environment. Contributions should retain their origin and terms of reuse. A contributor can learn from the changes made by people who applied the lesson elsewhere.

## What would count as progress?

**Can an independent recipient solve an unfamiliar problem using a lesson discovered elsewhere?** The [transfer protocol](research/benchmarks/v3-transfer-v1/protocol.md) was frozen before data collection. It compares a learned lesson with an ordinary test, a simple typed rule and a baseline without transferred knowledge. It counts every assigned task, including those left open.

**When does a lesson pay for itself?** At equal cost, how many more unfamiliar problems can a team finish and verify? At equal quality and coverage, how many paid calls and hours of review can it avoid? Count failed checks, upkeep and good solutions displaced by bad lessons. Compare against regression tests and ordinary retrieval. Then switch providers and measure again.

**Measure electricity directly.** Compare the same workload at matched quality and coverage. Report GPU hours, kilowatt-hours and total cost per independently verified solution, alongside totals for the full workload. Count training, failed attempts, local CPU work and distribution. Track human review time separately. Mark missing energy measurements as unknown. A claim about electricity requires a direct measurement.

**Test the collective gain.** Give an independent team two discoveries from different sources, then compare each alone, both together and an equally funded local effort. Can the combination solve a new class of problem? Repeat after a source is withdrawn. Keep every conclusion that still has independent support. This proposed test goes beyond the [frozen transfer study](research/benchmarks/v3-transfer-v1/protocol.md).

**Test independence as a product feature.** Two teams install from an independent copy, exchange a lesson and process a withdrawal with the founding team’s services offline. A third maintainer then moves an existing journal to a compatible implementation. This is the standard of continuity we want for people who invest years in the system.

<details>
<summary><strong>Where to contribute · Code, research and independent deployment</strong></summary>

| Area | Starting point | First useful result |
|---|---|---|
| Human agency and public access | [Vision](VISION.md) · [Governance](GOVERNANCE.md) · [Privacy](PRIVACY.md) | Demonstrate that a user can leave with a usable copy |
| Reader, world model and learning | [Components](docs/architecture/README.md) · [Reader contract](docs/specifications/reader-port.md) | Turn a contested claim into a narrower, testable one |
| Peer exchange | [Exchange design](docs/specifications/README.md) · [Security](SECURITY.md) | Reproduce evidence without sharing either project |
| Evaluation | [Research](RESEARCH.md) · [What we learned](research/FINDINGS.md) · [Experiment records](research/records/README.md) · [Roadmap](ROADMAP.md) | Measure negative transfer on a new workload |
| Parallel development | [Collaboration guide](docs/COLLABORATION.md) · [Twelve worktrees](docs/worktrees.md) | Choose a scoped task and its acceptance test |

</details>

## The people behind it

[Jalal Jafari](https://github.com/jalaljafari2009) founded NovoXpertAGI, set the goals and created the [ERGT](https://github.com/jalaljafari2009/ERGT) engine. The founder makes the final decision on each merge.

| Collaborator | What they brought |
|---|---|
| **Fateme** ([@Fateme-shhmhmdi](https://github.com/Fateme-shhmhmdi)) | Rules that need a [second origin](https://github.com/jalaljafari2009/NovoXpertAGI/pull/45), can be [challenged](https://github.com/jalaljafari2009/NovoXpertAGI/pull/51) and are [taken back only by those who gave them](https://github.com/jalaljafari2009/NovoXpertAGI/pull/53). A withdrawn source [cannot return as a copy](https://github.com/jalaljafari2009/NovoXpertAGI/pull/60) unnoticed. Also the [equal-budget comparison](https://github.com/jalaljafari2009/NovoXpertAGI/pull/29) and parts of Design 3.0 |
| **Farhad** ([@Farhad-Valipour](https://github.com/Farhad-Valipour)) | The brain [asks the one question it is missing](https://github.com/jalaljafari2009/NovoXpertAGI/pull/44) and [follows a goal](https://github.com/jalaljafari2009/NovoXpertAGI/pull/52) until it can answer or has to stop |
| **Nasibeh** ([@NasibehAramideh](https://github.com/NasibehAramideh)) | The [first reader trained on open data](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43), and the discovery of a [counting error](https://github.com/jalaljafari2009/ERGT/pull/2) in our reports |

AI assistants help to write code, tests and text. People decide what is accepted. Everyone whose first result is accepted is added here, under the name they choose. [Join us](CONTRIBUTING.md).

## An open invitation to humanity

**You should benefit even if you never contribute a line of code, a byte of data or a second of compute.** If you do want to help, the most valuable contribution may be an observation that everybody else missed.

**We welcome partners who want to test these ideas with us.** A university lab could independently reproduce a result. A company could run a workplace pilot and measure electricity use. Investors could help fund both trials and a demonstration that a new team can operate the system independently. [Propose a test or a pilot](https://github.com/jalaljafari2009/NovoXpertAGI/discussions).

**Bring one problem from a part of the world this graph cannot yet understand.** Write down the expected outcome, the conditions that matter and one way your explanation could be wrong. Use invented data. Community translations are welcome. Use English in the canonical repository and invented examples for other scripts.

[**Share one tested solution**](https://github.com/jalaljafari2009/NovoXpertAGI/issues/new?template=tested-solution.yml) from a question that cost you time or tokens. Describe what worked, what failed and how a stranger could test it. If you measured tokens or time, report the original effort and the cost of reuse. Leave out private prompts, credentials and customer data. You need no GPU or programming experience, and you may use public results even if you share nothing. Volunteers can ask for a scoped task from the [pinned *Start here* issue](https://github.com/jalaljafari2009/NovoXpertAGI/issues/26).

We invite programmers to build interoperable nodes, researchers to test the hypothesis, linguists to challenge missing distinctions, educators to design transfer tasks, and communities to maintain independent implementations. A finding that disproves an assumption can save everyone years of work. [Choose your first contribution](CONTRIBUTING.md).

*Every question can contribute to knowledge. Every experiment can contribute to understanding. Every computer can contribute to intelligence. Every human should benefit.*

[MIT license](LICENSE) · [Article (PDF)](research/papers/distributed-collective-intelligence-2nd-edition.pdf) · [First position paper (PDF)](research/papers/global-brain-preprint.pdf) · [Cite this project](CITATION.cff)

The [research data](research/data/README.md) carry their own licence, [CC BY-NC 4.0](research/data/NOTICE.md).
