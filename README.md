<p align="center"><a href="research/papers/distributed-collective-intelligence.pdf"><img src="docs/assets/hero.png" width="100%" alt="NovoXpertAGI. Intelligence that grows while it works. It learns from one checked experience. It doubts, asks and corrects itself. It can give knowledge back. The picture shows a brain made of a graph: checked lessons arrive from three people, one node holds a question, one rule has been withdrawn."></a></p>

*The goal in one picture. Orange ticks are checked lessons that people bring in. The question mark is a doubt that becomes a question. The dashed circle is a rule that was withdrawn with its source.*

# NovoXpertAGI

[![checks](https://github.com/jalaljafari2009/NovoXpertAGI/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/jalaljafari2009/NovoXpertAGI/actions/workflows/checks.yml) [![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#start-with-an-ordinary-computer) [![discussions](https://img.shields.io/badge/discussions-open-brightgreen.svg)](https://github.com/jalaljafari2009/NovoXpertAGI/discussions)

> ### 📄 Start with the article: [Distributed Collective Intelligence](research/papers/distributed-collective-intelligence.pdf)
> The complete design of the brain in one document, about 100 pages: from the first word of an input to a decision, a question, a learned rule and its withdrawal. With formulas, code addresses, results, failures and the evidence that would prove us wrong. The first two pages are written for every reader. [PDF](research/papers/distributed-collective-intelligence.pdf) · [TeX source](research/papers/distributed-collective-intelligence.tex)

## Today's AI has to be trained again to become stronger. We are building one that grows while it works.

**NovoXpertAGI is an open architecture for the next generation of artificial general intelligence: self-improving, distributed, and owned by the people who use it.** It learns from single checked experiences. It doubts, asks, corrects itself and can give knowledge back.

[What we learned](research/FINDINGS.md) · [Experiment records](research/records/README.md) · [Row data: check our numbers](research/data/README.md) · [The ERGT engine](https://github.com/jalaljafari2009/ERGT) · [Design 3.0](docs/DESIGN_3.md) · [Project status](docs/STATUS.md) · [Task board](docs/TASKS.md) · [Discussions](https://github.com/jalaljafari2009/NovoXpertAGI/discussions) · [Join us](CONTRIBUTING.md)

A large language model stores what it knows inside billions of weights. To make it much stronger, its maker trains a new generation on large GPU clusters. We separate two things that such a model mixes: **the skill of reading** and **the knowledge gained**.

- **A compact reader is trained beforehand and then stays fixed.** The one in our language experiments has 5.1 million trained parameters.
- **Knowledge lives outside it, in a graph** that grows with every checked answer. A new lesson counts from the next decision on, without a training run.
- **Every brain experiment here ran on an ordinary server processor, without a GPU.**

| Question | Large language model | NovoXpertAGI, by design |
|---|---|---|
| How does it grow? | Mostly through another training run or a new generation. Notes and search can be added around it | One checked lesson at a time, during use |
| Where is the knowledge? | Spread over weights that nobody can read one by one | In explicit rules, each with its source, conditions and evidence |
| What if it is wrong? | The error is hard to locate and to remove | The rule is challenged, repaired or withdrawn, with everything that rests on it |
| What if it does not know? | It often answers anyway | It abstains. If a rule is missing, it names the pair to ask about |
| Who holds it? | Usually the operator of the model | The person who earned the lesson. Sharing is a choice |
| What does growth cost? | GPU time for training, on large clusters | A check and an entry in a graph, on the user's own computer |

> **Our claim.** General intelligence does not have to be one ever larger set of weights that nobody can inspect. It can be grown. A fixed reader turns each input into an explicit graph. An exact solver decides over that graph and abstains when the graph does not carry the answer. Every decision can be traced to the facts and rules it used. If a rule is missing, the trace shows which one to ask about. Every reply becomes a rule with a named origin, and the rule can be challenged, repaired and withdrawn. Such rules can move between machines without the data that produced them. *From the [article](research/papers/distributed-collective-intelligence.pdf)*

## What the brain can already do

These results come from our own controlled tests on synthetic tasks. Each link leads to the plan, the code and the limits.

| Ability | Seen in our tests |
|---|---|
| **It learns without retraining** | Eight observations and eight chosen replies raised correct answers from **14 to 52 of 80**, after a restart, with the teacher switched off and not one weight changed. [Brain 01.5](research/records/brain-01.5/README.md) |
| **It remembers** | The same 36 correct answers needed **8 questions instead of 53**. [LEARN02-B](research/records/learn02b/README.md) |
| **It doubts** | When a link was cut out of a chain, it abstained in **2,372 of 2,400** decisions instead of inventing the link. [ERGT-R1](https://github.com/jalaljafari2009/ERGT-R1) |
| **It follows evidence** | In 485 cases one edited fact had to change the answer. **It changed all 485**, and left the other 1,688 answers alone. [ERGT-R1](https://github.com/jalaljafari2009/ERGT-R1) |
| **Its decisions can be recomputed** | A second solver reproduced the decision and both costs in **all 2,304 replays**. [ERGT-R1](https://github.com/jalaljafari2009/ERGT-R1) |
| **It corrects itself** | With truthful replies, repair cut wrong answers after half-wrong lessons from **116 to 20**. [Brain 01.9](research/records/brain-01.9/README.md) |
| **It gives knowledge back** | After a source was withdrawn, **none of 16** rules resting on it survived, even under another name. [Brain 01.5](research/records/brain-01.5/README.md) |
| **It travels** | A lesson moved between two test workspaces without any source code, and could be recalled. [Transfer 01](research/records/code-readers/transfer-01/README.md) |

> **Where we stand.** This is a research prototype. The abilities above were shown one at a time, mostly on short synthetic family stories, with one reader and simulated teachers. Three proofs come next: a second, independent source of checking, a gain between independent users, and GPU savings measured on real work. General intelligence is the goal. It has not been reached.

### Learning you can see

<p align="center"><img src="docs/assets/brain-transfer.png" width="85%" alt="Two trials with 80 decisions each. Brain 01.4R: before, 18 correct, 1 wrong, 61 open. After, 58 correct, 2 wrong, 20 open. Brain 01.5: before, 14 correct, 3 wrong, 63 open. After, 52 correct, 2 wrong, 26 open."></p>

*Before and after learning, on 80 decisions about other families, after a restart and without the teacher. The reader's weights are the same in every bar. Removing the learned support brings the old totals back. The teacher was simulated, and the episodes were chosen so that a useful question existed. Figure 4 of the [article](research/papers/distributed-collective-intelligence.pdf).*

## How the brain works

A fixed reader turns tokens into a directed graph. An exact solver decides over that graph or abstains. The costs and rivals of the decision can suggest a question. The reply becomes a rule with a named origin. The rule is stored, challenged, repaired or withdrawn, and the next decision reads the store. **Geometry dies with the input. Records persist.**

<p align="center"><img src="docs/assets/brain-master.png" width="80%" alt="The chain of the brain in ten stations. Recomputed for every input: token, field, geometry with eight views, events. Kept with the decision: answer or abstain, and the trace with its question, what would have changed it. Persists across restarts: question, rule with two origins, memory with challenge, repair and withdrawal. Then the next decision, where rules enter the solver. Each station names its formulas and its code file."></p>

*The whole chain with its formulas and code files. **D** means demonstrated in our tests, **E** means experimental. The dashed arrow would let memory change a later reading. It was tried and has shown no repair yet. Master figure of the [article](research/papers/distributed-collective-intelligence.pdf), which explains every formula.*

**The engine is new.** [ERGT](https://github.com/jalaljafari2009/ERGT), Executable Relational Geometry and Transport, builds a geometry for every input: directed distances between the words, measured under eight laws at once. Once built, this geometry changes how the input tokens combine and which laws govern them. It decides which tokens may be joined, under which law, and which facts may enter the reasoning. A proposed relation reshapes the distances it was read from. The [formula handbook](https://github.com/jalaljafari2009/ERGT/blob/main/docs/handbook/README.md) gives every formula with its place in the code.

**The memory is a graph of claims, not a pile of text.** Every rule keeps its origin, scope and opposing evidence. Copies of one source count once. Withdrawing a source reaches every rule that is recorded as resting on it.

**The graph decides what to ask.** Where two explanations predict different answers, one question can settle which of them survives.

### A rule that nobody can remove is a prejudice

A brain must be able to doubt what it learned, replace the bad half and forget what rested on a false witness.

<p align="center"><img src="docs/assets/brain-life.png" width="95%" alt="The life of a rule. A proposed rule answers nothing. A second origin makes it supported, and it may answer. A question can challenge it. A yes supports it for the tested part only. A no makes it disputed, and it is no longer served. Two fresh families can repair it. Otherwise it is withheld. A withdrawn source withdraws the rule. New support starts again as a proposal."></p>

*No arrow leads from a doubt straight back to service without new evidence. The blue boxes are steps of our experiments, the others are states of the public store.*

### The complete design

<p align="center"><img src="docs/assets/brain-system.png" width="85%" alt="The system design. ERGT builds the geometry of an input and feeds a local world model. The system reasons, traces backward and asks whether the result is justified. If not, it chooses the next work: test, reread, ask or stop. If yes, it answers with a record, compares its prediction with the outcome, learns a candidate, challenges it and keeps a scoped, reversible lesson. A lesson can be exported to an independent site, which reproduces or disputes it. New evidence reopens the affected decisions."></p>

*The left loop learns from missing or failed evidence. The right loop lets another person's installation challenge a lesson. Parts have been tested one at a time. The complete flow is a proposal.*

## How the brain grew

Every step answered one question and set the next. The failures are part of the record.

| Step | Question | What we learned |
|---|---|---|
| [LEARN02](research/records/learn02/README.md) | Can the graph find a missing rule? | Yes. Several checked answers with elimination found 4 of 4 rules and gained 84 of 86 decisions |
| [Brain 01.1](research/records/brain-01.1/README.md) | Can the brain notice its own reading errors? | A broken reverse relation finds 65 % of them. Errors that agree with each other stay hidden |
| [Brain 01.2](research/records/brain-01.2T/README.md), [01.3](research/records/brain-01.3/README.md) | Where should it look when questions are few? | Where the decision depends on the answer. A simple list does nearly as well |
| [Brain 01.4](research/records/brain-01.4/README.md) | Does one question help other families later? | Yes, a net gain of 40 of a possible 58 after a restart. A renamed copy could still keep a withdrawn rule alive |
| [Brain 01.5](research/records/brain-01.5/README.md) | Can that gap be closed, and does transfer hold again? | Yes on both. Withdrawal now works by origin, and a second panel gained 38 of 63 |
| [Brain 01.6](research/records/brain-01.6/README.md) | Can it doubt a lesson it already accepted? | One question about the rule raised right minus wrong answers from 22 to 61. Without the lesson it would have been 86, so prevention still beats repair |
| [Brain 01.7](research/records/brain-01.7/README.md), [01.8](research/records/brain-01.8/README.md) | Can it relearn the wrong half of a lesson? | Yes, from two fresh families, with some new errors. Which policy is best stayed open |
| [Brain 01.9](research/records/brain-01.9/README.md) | Does a well-chosen third question help? | The panel could not tell. It showed something more important: two checks help only if they are truly independent |
| [Parallel-01](research/records/parallel-01/README.md) | Is a planned pair of questions better? Do shared lessons and 100,000 records work? | No gain was shown for the pair, and shared lessons were not shown to equal own learning. Two checked questions did help against no lesson, and with an index ordinary work stayed fast at 100,000 records. After a withdrawal the graph dropped every answer that had lost its support, while a flat table kept 342. Most of those 342 were still true, but nothing vouched for them any more. All replies were simulated |
| **Under way** | Do two checkers that were really built apart make different mistakes? | The largest known risk depends on it. A volunteer is [writing the second checker](https://github.com/jalaljafari2009/NovoXpertAGI/issues/25), and the [comparison](https://github.com/jalaljafari2009/NovoXpertAGI/pull/62) is in review. No result yet |
| **Under way** | Can anyone train the reader on open data? | The first of four training runs is done. On its development set the reader answered [485 of 600 questions correctly, none wrongly, and left 115 open](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43). All 115 stories contain one wording that it had not seen in training. The final test panels are still closed |

[What we learned](research/FINDINGS.md) tells the whole story by topic, with the claims we later corrected.

## Why this can matter

- **Value accumulates.** A checked lesson remains an asset with an owner, evidence and conditions. It is built to outlive a change of model or provider.
- **Every user can make it stronger.** More people bring more tests and more counterexamples. The network is designed to gain from its members without collecting their data in one place.
- **Less demand for GPUs.** A rule that settles a familiar case can replace a call to a large model. How much this saves has not been measured yet.
- **Trust can be inspected.** Origin, doubt, repair and withdrawal are part of the machinery.
- **Power is distributed.** People decide what their intelligence learns, what it shares and what it takes back.

> **You paid for the search. Who keeps the discovery?**
>
> You ask a language model for a fix. The first answer is plausible. You spend more tokens explaining why it fails, try a second approach and finally write a test that reveals the missing condition. You found the mistake and worked out what makes the answer right. What if you kept that discovery, and the next person could begin where you finished?

**Our ambition is to build a form of intelligence that humanity can develop together, inspect independently and use without permission from a single operator.**

## The application: Design 3.0 in one picture

<p align="center"><img src="docs/assets/design-3-loop.svg" width="100%" alt="The decision loop of Design 3.0. Local observations pass through the reader and, together with the public seed, feed a persistent world model. The graph picks one action: use a local skill, check a doubtful relation, or ask a teacher if the owner allows it. An independent check of the result returns a new observation to the loop. With the owner's approval, a lesson goes to a peer."></p>

*Solid teal parts run today in one local rehearsal on invented data. Dashed amber parts are proposed. The next section gives the details.*

- **A reader builds the geometry.** For each new observation, such as a code change or a test result, it works out who did what to which thing and which readings remain possible. In Design 3.0 that reader is [ERGT](https://github.com/jalaljafari2009/ERGT), a separate open project.
- **A world model remembers.** It keeps events, supporting and opposing evidence, and the rules that survived a test, each with its scope and version. A correction or withdrawal must reach every decision that relied on the old belief.
- **The graph picks one useful next action.** It works back from the goal to the missing condition and forward from the evidence to what is possible. It takes one step, looks at the result and decides again. Stopping with a clear reason is a valid choice.
- **The owner sets the limits.** Goal, budget, permissions and every export belong to a person. The question budget for outside teachers starts at zero.
- **A seed makes a new node useful.** Every installation should start with a compatible reader and a reviewed package of events, rules, checks and counterexamples.
- **It learns by testing rival explanations.** The node looks for the cheapest case where two explanations predict different outcomes, checks it and keeps the simplest rule that survives.
- **Peers exchange lessons voluntarily.** A lesson travels as data, never as a program. The recipient tests it again. The exchange must work without the founder.

Read [the full design](docs/DESIGN_3.md) or its [printable PDF](docs/NovoXpertAGI-design-3.pdf).

## What runs today, and what does not

**Current stage: research prototype.** This table is about the application you can install. It runs offline, on invented data or on one file you choose. The brain experiments above are research code, and only parts of them have reached the application.

| Part | Runs today, with tests | Proposed or missing |
|---|---|---|
| Reader | The [contract](docs/specifications/reader-port.md), a labelled test double, a small non-learned baseline for code and an adapter for a local [ERGT](https://github.com/jalaljafari2009/ERGT) install | **No ERGT reader for code exists.** A request for it stops with a reason and never falls back to the test double |
| World model | A local [journal](core/orchestration/world.py) with evidence, corrections and withdrawals. Only the supplier of a source or the owner may withdraw it, and an exact copy of a withdrawn story stays [on hold](docs/specifications/evidence-and-flow.md#copies-on-hold) until the owner releases it | Recognizing a reworded copy. The index for 100,000 records |
| Choosing an action | A [planner and dispatcher](core/orchestration/README.md) that take one permitted step and replan. `pursue` [follows one question](docs/specifications/reader-port.md#follow-one-goal) until it is answered, has to be asked or must stop | A learned policy for when to reuse, investigate or stop |
| Learning | A person teaches a rule. It is [provisional](docs/specifications/reader-port.md#provisional-and-confirmed) until a second independent origin confirms it, and it can be [challenged](docs/specifications/reader-port.md#challenge-a-rule). `draft` prepares the one missing question | Deriving a rule from several answers, as in the experiments, and proposing a better rule after a challenge |
| Seed | Nothing in `main`. A first [package of family rules](https://github.com/jalaljafari2009/NovoXpertAGI/pull/57) is in review | A reviewed package for other fields and its 100-record audit |
| Peer exchange | Preview, exact approval, import and withdrawal between local journals | Signatures, transport and any live network |
| Editor | Three local actions in [VS Code](applications/vscode/README.md), checked on Windows | macOS and Linux checks, and a volunteer pilot |

The [status page](docs/STATUS.md) links the evidence for each row, and [From research to the application](docs/RESEARCH_TO_PRODUCT.md) shows which experiment stands behind each part and which task comes next. Transfer between people and cost savings are unproven.

### The life of a rule, in commands

These commands work on the relations that `read` stored. None of them starts a reader, contacts anybody or teaches by itself.

| Command | What it does |
|---|---|
| `confirm`, `teach` | A person confirms a relation or teaches a rule, on one named story |
| `ask` | Answers from the graph and names the relations and rules of the derivation it shows, or the rules that are missing. It does not name a missing relation |
| `draft`, `pursue` | Prepares the one missing question, or follows a goal within a budget of questions |
| `challenge` | Puts a rule under doubt. It is held, and nothing is deleted |
| `withdraw`, `release` | Takes back a rule, or a story with everything that rests on it. `release` lets a held copy count again |

`python -B applications/cli/v3.py --help` shows each one with an example. **One limit comes first:** `read` needs a local ERGT install with a trained reader, and we do not supply one yet. The [open reader](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43) is meant to close that gap.

## Follow one fix through the loop

A shop's software retries an order for 100 and receives the same receipt twice. The balance started at 1,000 units. Was the customer charged once or twice? The receipts fit both stories. The useful next action is to read the balance: 900 means one charge, 800 means two.

```sh
python -B applications/cli/v3.py check
python -B applications/cli/v3.py check --execute --implementation none
```

The first command stops at `unresolved` and names the next observation, `inspect_balance`. The second reads the balance of an invented shop with no duplicate protection, finds 800 and rejects the fix. Every result says `provider: fixture`, because a test double stands in for the reader.

Now a second shop reuses the same order number for 17 units. A rule that compares only numbers would drop a real order. The better rule includes who issued the number, and the second shop is the counterexample worth keeping. This public example is excluded from every evaluation.

## Try one local change in VS Code

The [editor preview](applications/vscode/README.md) works on the file you choose. **Check My Fix** points out a possible change in behavior. **Remember This** saves a personal reminder for that file. **Continue Elsewhere** drafts a handoff for another session. No model, account or network connection is required. The preview performs static checks and runs no project tests. See the [build and pilot plan](docs/CLAUDE_VSCODE_PLAN.md).

## Watch a goal select its next worker

The owner asks for a checked preview of a catalogue entry. The planner finds a missing fact. Is `042` a quantity or an identifier? In the [working example](research/experiments/orchestration/README.md), registering a local dictionary reader lets the planner find a route that the original fixed sequence misses. If permission is withdrawn, the next step stops.

```sh
python -B scripts/orchestration_demo.py --check
python -B scripts/orchestration_demo.py --trace
```

The planner and the fixed sequence agree on nine of ten invented cases. The tenth shows a new route when the available reader changes. A fair test against a flexible alternative is still missing.

## Three commitments to the public

### 1. Put people in control

A person's history of questions, decisions, failed experiments and discoveries may represent years of work. Their personal node should remain useful if they change a model, disconnect from the network or leave a service. The owner chooses what an agent may read, change or send. A team may keep its entire graph private.

### 2. Protect the freedom to think, investigate and disagree

A single institution controlling the only useful copy of a reasoning system can change the cost and conditions of asking a question. We want people to be able to repeat a disputed experiment offline, reject a ranking, retain contradictory evidence and run an independent branch. That includes the freedom to disagree with this project's founder. Open formats, reproducible tests, independent mirrors and replaceable components are the technical means of exercising that freedom.

### 3. Make accumulated knowledge a public benefit

A contribution can be a question with an overlooked constraint, a human correction, a tested method, a translation or an example of failure. We want a small community to benefit from a discovery made elsewhere and to correct a rule that ignores its experience. Contributions should carry their origin, scope and reuse terms. Participation in the public graph, external model use and donation of compute must be separate choices.

## A personal node and a global graph

This section describes the goal. The global graph would be the set of claims that people can exchange, rebuild and challenge. No device would need all of it and no server would own it. Each node would keep the public knowledge it chooses, a private journal and the peer lessons it has tested.

<p align="center"><img src="docs/assets/personal-node-and-network.svg" width="100%" alt="A personal node works offline. Observations pass through the reader into a versioned world model, which leads to one bounded action, an independent check and a new observation. Everything stays private by default. If the owner approves the exact text, a lesson goes to independent networks. Another owner quarantines it and runs a local check. A reply returns as untrusted data and is checked locally first. The networks are proposed, not built."></p>

*Solid teal parts run today in one local rehearsal. Dashed amber parts, including every network, are proposed.*

A librarian asks an assistant to clean a spreadsheet. The assistant changes `007` to `7`, and a search for the exact catalogue code now fails. With permission, two invented examples could teach a second library when a leading zero matters, without publishing either catalogue.

![A proposal to remove leading zeros is supported for stock counts and contradicted for catalogue codes, leading to the next decision: ask whether the field is a quantity or an identifier.](research/papers/figures/figure-2-counterexample.png)

*The original proposal stays, and the revised rule records why it depends on the purpose of the field. The example uses invented data.*

Three decisions remain with the person: what to disclose, what to believe and what may run. Questions, files and traces stay local by default. A hundred copies of one finding still count as one source. Receiving a claim gives an agent no permission to install software, read files or send information.

**The founder exit test (proposed).** With every founder service disconnected, two people install from an independent copy, exchange a lesson and process a withdrawal. An unaffiliated maintainer builds a compatible successor and moves an existing private journal to it.

## What would count as progress?

**Can a donor learn something from a failure that helps a fresh, offline recipient solve an unfamiliar problem?** The design of the [transfer study](research/benchmarks/v3-transfer-v1/protocol.md) was frozen before any data. It compares a learned lesson with no lesson, an ordinary test and a simple typed rule. Unanswered tasks stay in the denominator. No result exists yet.

Earlier experiments already show that sharing can hurt. In our [separate synthetic lab](research/experiments/skill-transfer/lab/README.md), a solver with one personal skill solved 4 out of 66 tasks. Skills from six simulated sources brought that to 24 under the same 600-operation cap. On 30 unrelated tasks the count **fell from two to one**. Recurring patterns were intentionally planted. On 364 follow-up tasks at a 1,500-operation cap, six shared skills doubled the overall pass rate, gaining 85 solutions and losing 31. That comparison does not settle the question: when whole task families are resampled, [all four 95% cluster intervals include zero](docs/STATUS.md#measured-so-far-development-evidence-only), at both caps and for both policies. The step from 4 to 24 has no interval of its own, so read it as a count from one synthetic run, not as an established gain. In the one family the recipient already knew, the pass rate fell from 88.7% to 32.1%. The families were grouped after the experiment. In a [paired audit](research/experiments/skill-transfer/skill-effect-audit/README.md) one skill enabled 11 solutions and displaced 17.

No language model took part, so these numbers cannot measure a reduction in model use. They explain why Design 3.0 makes each recipient test a lesson and keep the right to decline it. Reproduce the 364-task comparison offline with `python -B research/experiments/skill-transfer/lab/strategy_replay.py --check` and read the [replay](research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md) and the [strategy review](docs/STRATEGY.md).

Why share at all? Suppose ten people solve the same recurring problem with the same model, each spending 8,000 tokens: 80,000 in total. If the first publishes a checked method and the next nine need 1,000 tokens each to adapt it, the total is 17,000. This is a hypothetical illustration, not a measurement. A real comparison must also count discovery, storage, verification, transmission and human effort.

## Start with an ordinary computer

Use Python 3.10+ with SQLite support. The examples require only the standard library, with no account, network, model or GPU. [A test](tests/privacy/test_no_network.py) runs the main examples and commands with every network call refused.

```sh
python -B core/world-model/trial.py
python -B research/experiments/skill-transfer/graph.py demo
```

To try a deliberate exchange, [follow the two-peer exercise](research/experiments/skill-transfer/docs/exchange.md). To check the whole project, run `python -B scripts/check.py` with Git installed.

## Where to work

| Area | Starting point | First useful result |
|---|---|---|
| Human agency and public access | [Vision](VISION.md) · [Governance](GOVERNANCE.md) · [Privacy](PRIVACY.md) | Demonstrate that a user can leave with a usable copy |
| Reader, world model and learning | [Components](docs/architecture/README.md) · [Reader contract](docs/specifications/reader-port.md) | Turn a contested claim into a narrower, testable one |
| Peer exchange | [Exchange design](docs/specifications/README.md) · [Security](SECURITY.md) | Reproduce evidence without sharing either project |
| Evaluation | [Research](RESEARCH.md) · [What we learned](research/FINDINGS.md) · [Experiment records](research/records/README.md) · [Roadmap](ROADMAP.md) | Measure negative transfer on a new workload |
| Parallel development | [Collaboration guide](docs/COLLABORATION.md) · [Twelve worktrees](docs/worktrees.md) | Choose a scoped task and its acceptance test |

## The people behind it

**Founder: Jalal Jafari** ([@jalaljafari2009](https://github.com/jalaljafari2009)), who had the idea, set the goals, created the [ERGT](https://github.com/jalaljafari2009/ERGT) engine and decides on every merge.

**Project collaborators**

| Collaborator | What they brought |
|---|---|
| **Fateme** ([@Fateme-shhmhmdi](https://github.com/Fateme-shhmhmdi)) | Rules that need a [second origin](https://github.com/jalaljafari2009/NovoXpertAGI/pull/45), can be [challenged](https://github.com/jalaljafari2009/NovoXpertAGI/pull/51) and are [taken back only by those who gave them](https://github.com/jalaljafari2009/NovoXpertAGI/pull/53). A withdrawn source [cannot return as a copy](https://github.com/jalaljafari2009/NovoXpertAGI/pull/60) unnoticed. Also the [equal-budget comparison](https://github.com/jalaljafari2009/NovoXpertAGI/pull/29) and parts of Design 3.0 |
| **Farhad** ([@Farhad-Valipour](https://github.com/Farhad-Valipour)) | The brain [asks the one question it is missing](https://github.com/jalaljafari2009/NovoXpertAGI/pull/44) and [follows a goal](https://github.com/jalaljafari2009/NovoXpertAGI/pull/52) until it can answer or has to stop |
| **Nasibeh** ([@NasibehAramideh](https://github.com/NasibehAramideh)) | The [first reader trained on open data](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43), and the discovery of a [counting error](https://github.com/jalaljafari2009/ERGT/pull/2) in our reports |

AI assistants help to write code, tests and text. People decide what is accepted. Everyone whose first result is accepted is added here, under the name they choose. [Join us](CONTRIBUTING.md).

## An open invitation to humanity

**Bring one problem from a part of the world this graph cannot yet understand.** Write down the expected outcome, the conditions that matter and one way your explanation could be wrong. Use invented data. Community translations are welcome. Use English in the canonical repository and invented examples for other scripts.

**Not convinced? Tell us why.** Questions and criticism are welcome in the [discussions](https://github.com/jalaljafari2009/NovoXpertAGI/discussions), without a task and without code.

**A first contribution you can make today:** [share one tested solution](https://github.com/jalaljafari2009/NovoXpertAGI/issues/new?template=tested-solution.yml) with one result worth saving from a question that cost you time or tokens. Describe what worked, what failed and how a stranger could test it. If you measured tokens or time, report the original effort and the cost of reuse. Leave out private prompts, credentials and customer data. You need no GPU or programming experience, and you may use public results even if you share nothing. Volunteers can ask for a scoped task from the [pinned *Start here* issue](https://github.com/jalaljafari2009/NovoXpertAGI/issues/26).

We invite programmers to build interoperable nodes, researchers to test the hypothesis, linguists to challenge missing distinctions, educators to design transfer tasks, and communities to maintain independent implementations. A finding that disproves an assumption can save everyone years of work. [Choose your first contribution](CONTRIBUTING.md).

*Every question can contribute to knowledge. Every experiment can contribute to understanding. Every computer can contribute to intelligence. Every human should benefit.*

[MIT license](LICENSE) · [Article (PDF)](research/papers/distributed-collective-intelligence.pdf) · [First position paper (PDF)](research/papers/global-brain-preprint.pdf) · [Cite this project](CITATION.cff)

The folder [`research/data`](research/data/README.md) is not under MIT and has its own licence, [CC BY-NC 4.0](research/data/NOTICE.md).
