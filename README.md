<p align="center"><a href="https://github.com/jalaljafari2009/NovoXpertAGI/issues/new?template=tested-solution.yml"><img src="docs/assets/banner.png" width="100%" alt="You paid for the tokens. Who keeps the knowledge? Share one tested solution."></a></p>

# NovoXpertAGI

**A global, distributed, continually learning cognitive graph for the pursuit of artificial general intelligence.**

[Design 3.0](docs/DESIGN_3.md) · [Built or proposed](docs/V3.md) · [Project status](docs/STATUS.md) · [Task board](docs/TASKS.md) · [Roadmap](ROADMAP.md) · [Manifesto](MANIFESTO.md) · [Papers](research/papers/README.md) · [Join us](CONTRIBUTING.md) · [MIT](LICENSE)

> **You paid for the search. Who keeps the discovery?**
>
> You ask a language model for a fix. The first answer is plausible. You spend more tokens explaining why it fails, try a second approach and finally write a test that reveals the missing condition. You found the mistake and worked out what makes the answer right. What if you kept that discovery, and the next person could begin where you finished?

The useful result of that work is small: a rule, the conditions under which it holds, the evidence, one counterexample and a check that anyone can repeat. NovoXpertAGI is a design for keeping it. **The lesson stays with the person who earned it, works offline and moves to another tool or another person only when its owner decides.** Someone who cannot contribute compute or data should still benefit.

**Our ambition is to build a form of intelligence that humanity can develop together, inspect independently and use without permission from a single operator.** General intelligence is the research horizon. Nothing here has achieved it.

## Design 3.0 in one picture

<p align="center"><img src="docs/assets/design-3-loop.svg" width="100%" alt="The decision loop of Design 3.0. Local observations pass through the reader and, together with the public seed, feed a persistent world model. The graph picks one action: use a local skill, check a doubtful relation, or ask a teacher if the owner allows it. An independent check of the result returns a new observation to the loop. With the owner's approval, a lesson goes to a peer."></p>

*Solid teal parts run today in one local rehearsal on invented data. Dashed amber parts are proposed. The next section gives the details.*

- **A reader builds the geometry.** For each new observation, such as a code change or a test result, it works out who did what to which thing and which readings remain possible. In Design 3.0 that reader is ERGT, a separate private project.
- **A world model remembers.** It keeps events, supporting and opposing evidence, and the rules that survived a test, each with its scope and version. A correction or withdrawal must reach every decision that relied on the old belief.
- **The graph picks one useful next action.** It works back from the goal to the missing condition and forward from the evidence to what is possible. It takes one step, looks at the result and decides again. Stopping with a clear reason is a valid choice.
- **The owner sets the limits.** Goal, budget, permissions and every export belong to a person. The question budget for outside teachers starts at zero.
- **A seed makes a new node useful.** Every installation should start with a compatible reader and a reviewed package of events, rules, checks and counterexamples.
- **It learns by testing rival explanations.** The node looks for the cheapest case where two explanations predict different outcomes, checks it and keeps the simplest rule that survives.
- **Peers exchange lessons voluntarily.** A lesson travels as data, never as a program. The recipient tests it again. The exchange must work without the founder.

Read [the full design](docs/DESIGN_3.md) or its [printable PDF](docs/NovoXpertAGI-design-3.pdf).

## What runs today, and what does not

**Current stage: research prototype.** Everything that runs is offline, on invented data or on one file you choose.

| Part | Runs today, with tests | Proposed or missing |
|---|---|---|
| Reader | The [contract](docs/specifications/reader-port.md), a labelled test double, a small non-learned baseline for code and an adapter for a private ERGT install | **No ERGT reader for code exists.** A request for it stops with a reason and never falls back to the test double |
| World model | A local [journal](core/orchestration/world.py) with evidence, corrections and withdrawals | Rebuilding views from real readings |
| Choosing an action | A [planner and dispatcher](core/orchestration/README.md) that take one permitted step and replan | A learned policy for when to reuse, investigate or stop |
| Learning | Comparison of fixed rival rules, and a question drafted locally | Inducing new rules. No learning gain has been measured |
| Seed | Nothing | The starting package and its 100-record audit |
| Peer exchange | Preview, exact approval, import and withdrawal between local journals | Signatures, transport and any live network |
| Editor | Three local actions in [VS Code](applications/vscode/README.md), checked on Windows | macOS and Linux checks, and a volunteer pilot |

The [status page](docs/STATUS.md) links the evidence for each row. Transfer between people and cost savings are unproven.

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

A single institution controlling the only useful copy of a reasoning system can change the cost and conditions of asking a question. We want people to be able to repeat a disputed experiment offline, reject a ranking, retain contradictory evidence and run an independent branch. That includes the freedom to disagree with this project's founders. Open formats, reproducible tests, independent mirrors and replaceable components are the technical means of exercising that freedom.

### 3. Make accumulated knowledge a public benefit

A contribution can be a question with an overlooked constraint, a human correction, a tested method, a translation or an example of failure. We want a small community to benefit from a discovery made elsewhere and to correct a rule that ignores its experience. Contributions should carry their origin, scope and reuse terms. Participation in the public graph, external model use and donation of compute must be separate choices.

## A personal node and a global graph

The global graph is the set of claims that people can exchange, rebuild and challenge. No device needs all of it and no server owns it. Each node keeps the public knowledge it chooses, a private journal and the peer lessons it has tested.

<p align="center"><img src="docs/assets/personal-node-and-network.svg" width="100%" alt="A personal node works offline. Observations pass through the reader into a versioned world model, which leads to one bounded action, an independent check and a new observation. Everything stays private by default. If the owner approves the exact text, a lesson goes to independent networks. Another owner quarantines it and runs a local check. A reply returns as untrusted data and is checked locally first. The networks are proposed, not built."></p>

*Solid teal parts run today in one local rehearsal. Dashed amber parts, including every network, are proposed.*

A librarian asks an assistant to clean a spreadsheet. The assistant changes `007` to `7`, and a search for the exact catalogue code now fails. With permission, two invented examples could teach a second library when a leading zero matters, without publishing either catalogue.

![A proposal to remove leading zeros is supported for stock counts and contradicted for catalogue codes, leading to the next decision: ask whether the field is a quantity or an identifier.](research/papers/figures/figure-2-counterexample.png)

*The original proposal stays, and the revised rule records why it depends on the purpose of the field. The example uses invented data.*

Three decisions remain with the person: what to disclose, what to believe and what may run. Questions, files and traces stay local by default. A hundred copies of one finding still count as one source. Receiving a claim gives an agent no permission to install software, read files or send information.

**The founder exit test (proposed).** With every founder service disconnected, two people install from an independent copy, exchange a lesson and process a withdrawal. An unaffiliated maintainer builds a compatible successor and moves an existing private journal to it.

## What would count as progress?

**Can a donor learn something from a failure that helps a fresh, offline recipient solve an unfamiliar problem?** The design of the [transfer study](research/benchmarks/v3-transfer-v1/protocol.md) was frozen before any data. It compares a learned lesson with no lesson, an ordinary test and a simple typed rule. Unanswered tasks stay in the denominator. No result exists yet.

Earlier experiments already show that sharing can hurt. In our [separate synthetic lab](research/experiments/skill-transfer/lab/README.md), a solver with one personal skill solved 4 out of 66 tasks. Skills from six simulated sources brought that to 24 under the same 600-operation cap. On 30 unrelated tasks the count **fell from two to one**. Recurring patterns were intentionally planted. On 364 follow-up tasks at a 1,500-operation cap, six shared skills doubled the overall pass rate, gaining 85 solutions and losing 31. In the one family the recipient already knew, the pass rate fell from 88.7% to 32.1%. The families were grouped after the experiment. In a [paired audit](research/experiments/skill-transfer/skill-effect-audit/README.md) one skill enabled 11 solutions and displaced 17.

No language model took part, so these numbers cannot measure a reduction in model use. They explain why Design 3.0 makes each recipient test a lesson and keep the right to decline it. Reproduce the 364-task comparison offline with `python -B research/experiments/skill-transfer/lab/strategy_replay.py --check` and read the [replay](research/experiments/skill-transfer/lab/STRATEGY_REPLAY.md) and the [strategy review](docs/STRATEGY.md).

Why share at all? Suppose ten people solve the same recurring problem with the same model, each spending 8,000 tokens: 80,000 in total. If the first publishes a checked method and the next nine need 1,000 tokens each to adapt it, the total is 17,000. This is a hypothetical illustration, not a measurement. A real comparison must also count discovery, storage, verification, transmission and human effort.

## Start with an ordinary computer

Use Python 3.10+ with SQLite support. The examples require only the standard library, with no account, network, model or GPU.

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
| Evaluation | [Research](RESEARCH.md) · [Roadmap](ROADMAP.md) | Measure negative transfer on a new workload |
| Parallel development | [Collaboration guide](docs/COLLABORATION.md) · [Twelve worktrees](docs/worktrees.md) | Choose a scoped task and its acceptance test |

## An open invitation to humanity

**Bring one problem from a part of the world this graph cannot yet understand.** Write down the expected outcome, the conditions that matter and one way your explanation could be wrong. Use invented data. Community translations are welcome. Use English in the canonical repository and invented examples for other scripts.

**A first contribution you can make today:** [share one tested solution](https://github.com/jalaljafari2009/NovoXpertAGI/issues/new?template=tested-solution.yml) with one result worth saving from a question that cost you time or tokens. Describe what worked, what failed and how a stranger could test it. If you measured tokens or time, report the original effort and the cost of reuse. Leave out private prompts, credentials and customer data. You need no GPU or programming experience, and you may use public results even if you share nothing. Volunteers can pick a scoped task from the [pinned *Start here* issue](https://github.com/jalaljafari2009/NovoXpertAGI/issues/26).

We invite programmers to build interoperable nodes, researchers to test the hypothesis, linguists to challenge missing distinctions, educators to design transfer tasks, and communities to maintain independent implementations. A finding that disproves an assumption can save everyone years of work. [Choose your first contribution](CONTRIBUTING.md).

*Every question can contribute to knowledge. Every experiment can contribute to understanding. Every computer can contribute to intelligence. Every human should benefit.*

[MIT license](LICENSE) · [Position paper (PDF)](research/papers/global-brain-preprint.pdf) · [Cite this project](CITATION.cff)
