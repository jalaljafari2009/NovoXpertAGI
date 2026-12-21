# NovoXpertAGI

**A global, distributed, continually learning cognitive graph for the pursuit of artificial general intelligence.**

[Technical paper](research/papers/architecture.md) · [Manifesto](MANIFESTO.md) · [Architecture](docs/architecture/README.md) · [Product blueprint](docs/blueprints/shared-skills.md) · [Research questions](RESEARCH.md) · [Join us](CONTRIBUTING.md) · [MIT](LICENSE)

> When you ask a question, correct a model, run an experiment and finally discover what works, who gets to keep the resulting knowledge?

A teacher explains why a translation loses a distinction in her language. A programmer fixes a retry that duplicated a request. A researcher finds the one condition under which a published method fails. These people have each improved our understanding of the world. We want the next person facing a related problem to have a way to learn from them, even if they have never met, share no service and work in different languages.

**Our ambition is to build a form of intelligence that humanity can develop together, inspect independently and use without permission from a single operator.** Each participant should be able to keep a working copy of their own knowledge, learn from a public commons, and decide what to contribute. Someone who cannot contribute compute or data should still be able to benefit.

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

Each participant would hold a private world model of goals, current state, possible actions, predicted effects and constraints. A planner would choose tools or agents within the owner's permissions. The network would distribute selected, versioned knowledge and independent objections. Each receiver would decide what to trust, test and retain.

```mermaid
flowchart TD
    subgraph P["Personal node"]
        H["Human question or local test"] --> W["World model"]
        W --> D{"Useful skill available?"}
        D -->|Yes| A["Bounded action"]
        D -->|No| M["Optional model or human proposal"]
        M --> A
        A --> V["Compare outcome with prediction"]
        V --> W
        V --> R{"Owner approves sharing?"}
        R -->|No| L["Stay private"]
    end
    subgraph G["Independent knowledge networks"]
        R -->|Yes| S["Scoped claim and evidence"]
        S --> T["Independent replay"]
        T --> C["Confirmation or counterexample"]
    end
    C --> Q["Local review"]
    Q --> W
```

The diagram describes the target architecture. A global graph can emerge from interoperable partial copies. No device needs the full graph. Sharing a recipe grants no authority to execute it on another computer.

## Start with an ordinary computer

**Current stage: research prototype.** A coding assistant is our proposed first application. This repository contains offline experiments, component contracts and a research plan. It has no live public network, autonomous general agent or measurement of real-world GPU savings.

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

Every laptop that checks a proposed rule could help someone else avoid repeating an expensive search. The decisive comparison must count the cost of discovery, storage, verification and transmission, alongside human effort and model inference. [Our evaluation plan](research/benchmarks/README.md) tracks independent success, failed attempts, model use, generalization and cost together.

## Where to work

| Area | Starting point | First useful result |
|---|---|---|
| Human agency and public access | [Vision](VISION.md) · [Governance](GOVERNANCE.md) · [Privacy](PRIVACY.md) | Demonstrate that a user can leave with a usable copy |
| Representation and learning | [Components](docs/architecture/README.md) · [Paper](research/papers/architecture.md) · [Blueprint](docs/blueprints/shared-skills.md) | Turn a contested claim into a narrower, testable one |
| Distributed systems | [Exchange design](docs/specifications/README.md) · [Security](SECURITY.md) | Reproduce evidence without sharing either project |
| Evaluation | [Research](RESEARCH.md) · [Roadmap](ROADMAP.md) | Measure negative transfer on a new workload |
| Parallel development | [Twelve worktrees](docs/worktrees.md) | Choose a scoped task and its acceptance test |

## An open invitation to humanity

**Bring one problem from a part of the world this graph cannot yet understand.** Write down the expected outcome, the conditions that matter and one way your explanation could be wrong. Use invented data. A contribution in your own language is welcome.

We invite programmers to build interoperable nodes, researchers to test the hypothesis, linguists to challenge missing distinctions, educators to design transfer tasks, and communities to maintain independent implementations. A finding that disproves an assumption can save everyone years of work. [Choose your first contribution](CONTRIBUTING.md).

*Every question can contribute to knowledge. Every experiment can contribute to understanding. Every computer can contribute to intelligence. Every human should benefit.*

[MIT license](LICENSE)
