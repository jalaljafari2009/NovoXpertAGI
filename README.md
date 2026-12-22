<p align="center"><a href="https://github.com/jalaljafari2009/NovoXpertAGI/issues/new?template=tested-solution.yml"><img src="docs/assets/banner.png" width="100%" alt="You paid for the tokens. Who keeps the knowledge? Share one tested solution."></a></p>

# NovoXpertAGI

**A global, distributed, continually learning cognitive graph for the pursuit of artificial general intelligence.**

[Position paper](research/papers/global-brain.md) · [Technical paper](research/papers/architecture.md) · [Manifesto](MANIFESTO.md) · [Architecture](docs/architecture/README.md) · [Product blueprint](docs/blueprints/shared-skills.md) · [Research questions](RESEARCH.md) · [Project status](docs/STATUS.md) · [Join us](CONTRIBUTING.md) · [MIT](LICENSE)

> **You paid for the search. Who keeps the discovery?**
>
> You ask a language model a question. The first answer is plausible. You spend more tokens explaining why it fails, try a second approach and finally write a test that reveals the missing condition. You found the mistake and worked out what makes the answer right. What if the next person could begin where you finished?

A teacher explains why a translation loses a distinction in her language. A programmer fixes a retry that duplicated a request. A researcher finds the one condition under which a published method fails. These people have each improved our understanding of the world. We want the next person facing a related problem to have a way to learn from them, even if they have never met, share no service and work in different languages.

**Our ambition is to build a form of intelligence that humanity can develop together, inspect independently and use without permission from a single operator.** Each participant should be able to keep a working copy of their own knowledge, learn from a public commons, and decide what to contribute. Someone who cannot contribute compute or data should still be able to benefit.

## Try one local change in VS Code

The [editor preview](applications/vscode/README.md) uses the native planner on the file you choose. **Check My Fix** points out a possible change in behavior. **Remember This** saves a personal check for that file. **Continue Elsewhere** drafts a question for another session. No model, account or network connection is required for these actions. The preview performs static checks and runs no project tests. See the [build and pilot plan](docs/CLAUDE_VSCODE_PLAN.md) and [source decisions](docs/architecture/VSCODE_REUSE.md).

## Watch a goal select its next worker

The owner asks for a checked preview of a catalogue entry. The planner finds a missing fact. Is `042` a quantity or an identifier? In the [working example](research/experiments/orchestration/README.md), registering a local dictionary reader lets the planner find a route that the original fixed sequence misses. If permission is withdrawn, the next step stops.

```sh
python -B scripts/orchestration_demo.py --check
python -B scripts/orchestration_demo.py --trace
```

The [local core](core/orchestration/README.md) uses three views. The world model supplies accepted facts and open disputes. A capability graph describes what approved skills require and predict. A temporary plan links missing conditions to actions. One worker proposes a result, a checker tests it, and the next decision starts from fresh evidence.

Both schedules agree on nine of ten invented cases and both save two assigned action units after the same objection. The tenth case demonstrates composition when the available reader changes. We still need a fair test against a flexible alternative and a measurement of real costs. See the [implementation plan](docs/ORCHESTRATION_PLAN.md), [source decisions](docs/architecture/SOURCE_MAP.md) and [migration record](docs/MIGRATION.md).

## Three commitments to the public

### 1. Put people in control

A person's history of questions, decisions, failed experiments and discoveries may represent years of work. Their personal node should remain useful if they change a model, disconnect from the network or leave a service. The owner chooses what an agent may read, change or send. A team may keep its entire graph private.

### 2. Protect the freedom to think, investigate and disagree

A single institution controlling the only useful copy of a reasoning system can change the cost and conditions of asking a question. We want people to be able to repeat a disputed experiment offline, reject a ranking, retain contradictory evidence and run an independent branch. That includes the freedom to disagree with this project's founders. Open formats, reproducible tests, independent mirrors and replaceable components are the technical means of exercising that freedom.

### 3. Make accumulated knowledge a public benefit

A contribution can be a question with an overlooked constraint, a human correction, a tested method, a translation or an example of failure. We want a small community to benefit from a discovery made elsewhere and to correct a rule that ignores its experience. Contributions should carry their origin, scope and reuse terms. Participation in the public graph, external model use and donation of compute must be separate choices.

## The scientific wager

Today's language models encode learned patterns in numerical parameters. A permitted interaction can expose a useful idea. A person can identify the missing condition. A controlled experiment can tell us whether an intervention changed the result. We propose representing that chain explicitly as **claims, evidence, causal hypotheses and composable skills**.

Every question can start a local investigation. A model's answer enters as a proposal. Only material the contributor is entitled to reuse may enter a shared package, with explicit review. Raw conversations, prompts and source files stay local by default. Observations of a model do not identify its internal weights or recover everything it knows.

**Can a network of personal world models learn to solve unfamiliar problems with fewer model calls and less total computation as tested experience accumulates?** General intelligence is our research goal. We need evidence of efficient learning and transfer across domains to assess progress. A large graph alone cannot establish it.

## A personal node and a global graph

The prototype holds one task in memory. The next step is to let each person keep a durable private history and rebuild the facts that supported any decision. The network would distribute selected, versioned knowledge and independent objections. Each receiver would decide what to trust, test and retain.

<p align="center"><img src="docs/assets/personal-node-and-network.svg" width="100%" alt="Inside a personal node that works offline, a question or local test feeds the world model. If a useful skill is available the node takes a bounded action, otherwise it may ask an optional model or a person. The outcome is compared with the prediction and the world model learns. If the owner approves sharing, a scoped claim with evidence goes to independent networks, where another owner replays it and returns a confirmation or counterexample, which passes local review before it can change the world model."></p>

![Two private graphs publish to two local collections that share one claim ID, "Keep 007", with an optional reply carrying new evidence.](research/papers/figures/figure-1-network.png)

*Personal nodes keep private histories. Independently operated collections exchange only approved records. A shared claim lets a second community attach new evidence without changing the first community's copy. Each owner decides which records to publish, test and keep.*

The diagram describes the target architecture. A global graph can emerge from interoperable partial copies. No device needs the full graph. Sharing a recipe grants no authority to execute it on another computer.

## One correction, two communities

A librarian asks an assistant to clean a spreadsheet. The assistant changes `007` to `7`, and a search for the exact catalogue code now fails. The librarian recognizes that the digits identify a book. A programmer turns that insight into a test. With the librarian's permission, two invented examples could teach a second library when a leading zero matters. Its staff might find an exception and share it back. Neither team needs to publish its catalogue or pay to repeat the whole exchange.

![A proposal to remove leading zeros is supported for stock counts and contradicted for catalogue codes, leading to the next decision: ask whether the field is a quantity or an identifier.](research/papers/figures/figure-2-counterexample.png)

*The graph keeps the original proposal and records why the revised rule depends on the purpose of the field. The example uses invented data.*

Three decisions always remain with the person. **What to disclose:** questions, project files and traces stay local by default. **What to believe:** anyone may keep an untested hypothesis, compare disagreeing reports or reject a community ranking. **What may run:** receiving a claim gives an agent no permission to install software, read local files or send information elsewhere. Read the full argument in the [position paper](research/papers/global-brain.md).

## Start with an ordinary computer

**Current stage: research prototype.** The first editor preview supports local review and handoff. This repository contains offline experiments, component contracts and a research plan. It has no live public network, autonomous general agent or measurement of real-world GPU savings.

Use Python 3.10+ with SQLite support. The examples require only the standard library, with no account, network, model or GPU.

```sh
python -B core/world-model/trial.py
python -B core/world-model/trial.py --json
python -B research/experiments/skill-transfer/graph.py demo
```

The first trial asks what happens when a message arrives twice. A stable, distinct key prevents a duplicate local insert. Reusing a key for two different intentions loses a legitimate message. Inspect the JSON graph to see both the evidence for the narrower hypothesis and the objection to the broader claim. The second demonstration lets two simulated peers learn and dispute a text transformation.

**Let a real test contribute locally.** In a POSIX shell run these lines together. The recorder receives a suite number of your choice and the previous command's exit status. It reads no test logs. A recorded result is an observation. Learning a reusable skill requires more evidence.

```sh
python -B -m unittest discover -s tests/unit -v
python -B research/experiments/skill-transfer/graph.py observe 7 "$?"
python -B research/experiments/skill-transfer/graph.py show
```

To try a deliberate exchange, [follow the two-peer exercise](research/experiments/skill-transfer/docs/exchange.md). To check the whole project, run `python -B scripts/check.py` with Git installed.

## What would count as progress?

In our [separate synthetic lab](research/experiments/skill-transfer/lab/README.md), a solver with one personal skill solved 4 out of 66 tasks. Adding skills from six simulated sources brought that to 24 under the same 600-operation cap. On 30 unrelated tasks the count **fell from two to one**. Recurring patterns were intentionally planted. All arms ran without language models, so these numbers cannot measure a reduction in model use.

A follow-up on 364 tasks shows both sides of sharing. At a 1,500-operation cap, six shared skills doubled the overall pass rate. They also cut the pass rate from 88.7% to 32.1% in the one family the recipient already knew, because a larger library widens every search step.

![Pass rate by task family: all 364 follow-up tasks 14.0% personal vs 28.8% shared; familiar triple 88.7% vs 32.1%; other five triples 1.3% vs 28.3%.](research/papers/figures/figure-3-pass-rate.png)

*Correct programs at the same operation cap. The shared library gained 85 solutions and lost 31. The grouping by family was examined after the experiment.* An average gain gives a community a reason to offer a skill. A person's own result gives them a reason to adopt or decline it, so the personal strategy always stays available. Reproduce every number offline with `python -B research/experiments/skill-transfer/lab/strategy_replay.py --check` and read the [replay](research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md) and the [strategy review](docs/STRATEGY.md).

**Can one shared skill hurt?** Our [paired audit](research/experiments/skill-transfer/skill-effect-audit/README.md) removes each skill in turn. On 364 tasks at the 1,500-operation cap, one skill enabled 11 solutions and displaced 17. The [integration review](docs/INTEGRATION_REVIEW.md) and [evaluation roadmap](docs/CLAUDE_ROADMAP.md) explain how contributors can test whether a graph helps a personal node decide when to use a shared skill.

Why share at all? Suppose ten people solve the same recurring problem with the same model, each spending 8,000 tokens: 80,000 in total. If the first publishes a checked method and the next nine need 1,000 tokens each to adapt it, the total is 17,000. This is a hypothetical illustration, not a measurement. Every laptop that checks a proposed rule could help someone else avoid repeating an expensive search. The decisive comparison must count the cost of discovery, storage, verification and transmission, alongside human effort and model inference. [Our evaluation plan](research/benchmarks/README.md) tracks independent success, failed attempts, model use, generalization and cost together.

## Where to work

| Area | Starting point | First useful result |
|---|---|---|
| Human agency and public access | [Vision](VISION.md) · [Governance](GOVERNANCE.md) · [Privacy](PRIVACY.md) | Demonstrate that a user can leave with a usable copy |
| Representation and learning | [Components](docs/architecture/README.md) · [Paper](research/papers/architecture.md) · [Blueprint](docs/blueprints/shared-skills.md) | Turn a contested claim into a narrower, testable one |
| Distributed systems | [Exchange design](docs/specifications/README.md) · [Security](SECURITY.md) | Reproduce evidence without sharing either project |
| Evaluation | [Research](RESEARCH.md) · [Roadmap](ROADMAP.md) | Measure negative transfer on a new workload |
| Parallel development | [Twelve worktrees](docs/worktrees.md) | Choose a scoped task and its acceptance test |

## An open invitation to humanity

**Bring one problem from a part of the world this graph cannot yet understand.** Write down the expected outcome, the conditions that matter and one way your explanation could be wrong. Use invented data. Community translations are welcome. Use English in the canonical repository and invented examples for other scripts.

**A first contribution you can make today:** [share one tested solution](https://github.com/jalaljafari2009/NovoXpertAGI/issues/new?template=tested-solution.yml) with one result worth saving from a question that cost you time or tokens. Describe what worked, what failed and how a stranger could test it. If you measured tokens or time, report the original effort and the cost of reuse. Leave out private prompts, credentials and customer data. You need no GPU or programming experience, and you may use public results even if you share nothing. Volunteers can pick a scoped task from the [pinned *Start here* issue](https://github.com/jalaljafari2009/NovoXpertAGI/issues/26).

We invite programmers to build interoperable nodes, researchers to test the hypothesis, linguists to challenge missing distinctions, educators to design transfer tasks, and communities to maintain independent implementations. A finding that disproves an assumption can save everyone years of work. [Choose your first contribution](CONTRIBUTING.md).

*Every question can contribute to knowledge. Every experiment can contribute to understanding. Every computer can contribute to intelligence. Every human should benefit.*

[MIT license](LICENSE) · [Position paper (PDF)](research/papers/global-brain-preprint.pdf) · [Cite this project](CITATION.cff)
