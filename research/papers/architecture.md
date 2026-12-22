# NovoXpertAGI — Toward Decentralized Artificial General Intelligence Through a Global, Continually Learning Cognitive Graph

[Position paper](global-brain.md) · [Project overview](../../README.md) · [Research agenda](../../RESEARCH.md) · [Orchestration plan](../../docs/ORCHESTRATION_PLAN.md)

**Architecture proposal and preliminary experiments · December 2026**

## Abstract

Who benefits when a person asks a model a question, recognizes an error in its answer and spends an afternoon testing a correction? That afternoon may contain the most valuable part of the exchange. It can teach a second person which condition matters, a third how to test it and a fourth how to use the same principle in another field.

NovoXpertAGI proposes a global graph built by people who retain control of their own machines. Each participant maintains a private world model, uses it to direct agents and can offer selected claims, skills and counterexamples for independent testing. Other participants can carry useful knowledge home, work offline and challenge it. We investigate whether that cycle can progressively support more general intelligence while reducing repeated inference.

A local orchestration example explores how an unmet requirement can give rise to a plan. Other experiments examine causal scope, skill exchange and transfer. In one synthetic search experiment, access to shared skills raised correct solutions from 4 to 24 across 66 tasks at one fixed budget. On unrelated tasks it reduced the count from 2 to 1. These results motivate a study of transfer. Artificial general intelligence (AGI), a working global network and net energy savings remain open research goals.

## 1. Three public commitments and one testable hypothesis

A service can give someone a correct answer today and still leave them unable to repeat the work tomorrow. The ability to keep an explanation, run its tests, revise its assumptions and carry it into another tool changes who has practical control over knowledge.

1. **Return agency to individuals.** Each owner chooses what their node remembers, which agents may act, what may leave the device and which models, if any, may assist. The owner can take a usable copy elsewhere.
2. **Protect freedom of inquiry.** A user can pursue a disputed hypothesis offline, decline an update and retain evidence that conflicts with the most popular view. A minority language community can maintain its own interpretation and publish its tests.
3. **Make the benefits public.** People may use openly licensed knowledge without contributing private examples, money or computing time. A well-designed counterexample and a translation can each make an existing skill useful to a new community.

Our first proposed application is a private coding assistant. Software gives us repeatable tests, versioned states and the ability to try changes on isolated copies. The harder question is whether a method learned there can transfer to domains with different vocabularies and weaker feedback.

**Hypothesis.** As independently verified experience accumulates, a node with access to the shared graph will solve a growing fraction of unseen tasks without human assistance or language-model calls, relative to the same node using personal experience alone, at comparable quality and total cost. A gain confined to repeated examples, a decline on new task families or costs shifted into unpaid review would weaken this hypothesis. We also expect a fall in the share of tasks requiring any model. Section 7 gives prospective decision criteria.

## 2. Anatomy of a personal world model

A proposed node $i$ maintains a typed, directed graph $G_i(t) = (V_i, E_i)$ at time $t$. It includes a private history and a selected view of external records. A world model adds an essential operation to that history. Given a state and a possible action, it predicts what will change and identifies observations that could disprove the prediction. This draws on research into predictive [world models](https://arxiv.org/abs/1803.10122) while leaving the representation of a predictor open.

| Node type | Example | Relation the graph must answer |
|---|---|---|
| State and goal | A retry occurred. Each logical event should appear once. | Which required property is missing? |
| Claim and scope | A delivery key stays stable across retries within this stream. | Which preconditions limit the claim? |
| Action and skill | Insert a record under a uniqueness constraint. | Which steps, resources and permissions does it require? |
| Prediction | A second delivery will leave the stored count unchanged. | Which observation would contradict it? |
| Observation and evidence | Counts before and after a controlled replay | Which version and test produced this result? |
| Policy and provenance | Local test data may never be sent to a remote service. | Who authorized the action and where did its inputs originate? |

Edges such as `requires`, `predicts`, `supports`, `contradicts`, `depends-on` and `supersedes` make the reasoning path inspectable. A hypothesis may have evidence on both sides. Revision creates a new version and retains the earlier context while permitted by the owner’s retention policy. A dependency change marks affected predictions for rechecking.

Recording that an action preceded a failure justifies a temporal link. A claim that the action caused the failure requires a comparison. Store an agent’s prediction before observing the outcome so an auditor can tell whether the system anticipated the result or explained it afterwards.

A laptop can start with a local event table, indexed relations, an isolated test runner and a bounded search procedure. A larger installation might add a learned predictor or specialized solver. The underlying question is the same. Can the node explain which evidence justified its next action, and can the owner stop it?

### Deriving a plan from evidence and capability

A personal node needs three views of the same decision. The world and evidence view records what is known, how it was observed and where reports disagree. The capability view describes which locally available actions can establish a condition. Each skill declares required facts, conditions that must remain true while acting, expected effects, cost and a way to check its result. The execution view is a temporary plan for the present goal and constraints. Earlier decisions can remain in the evidence history after the plan expires.

Let $F$ be the facts established in context and $T$ the conditions required for success. Start with the gap $T \setminus F$. For each missing condition, inspect the actions whose declared effects could establish it. Their unmet prerequisites create subgoals. A circular chain alone supplies no initial observation. A missing fact may justify an authorized measurement. A missing permission requires an owner decision or a different permitted route.

Test candidate steps forward from the observed state within a fixed budget. The [local dispatcher](../../agents/orchestrator/dispatch.py) receives one selected step. A worker's report can prompt a check. Only the outcome of that check can confirm the goal. If evidence invalidates a requirement, the node should reconsider affected work while preserving the owner's objective. In the proposed distributed system, a second owner can receive a scoped claim and still choose a different plan because the available facts, grants or bindings differ.

## 3. How an encounter becomes a skill

A person asks how to prevent duplicate records after an interrupted connection. A colleague suggests a fix. A language model may suggest another. A programmer supplies the missing condition. The system should distinguish the origin of each contribution from the strength of evidence supporting it.

Models encode capabilities across numerical parameters. Their observable answers can provide candidate explanations or procedures when reuse is permitted. A transcript cannot uniquely determine the underlying weights or establish that the graph has acquired all the model’s knowledge. The opportunity here is to turn a useful answer and a human correction into a procedure someone else can test independently.

```mermaid
flowchart TD
    Q["Question and goal"] --> H["Candidate explanation"]
    H --> P["Prediction and falsifier"]
    P --> A{"Permitted test?"}
    A -->|No| U["Keep unresolved"]
    A -->|Yes| T["Isolated comparison"]
    T --> C{"Outcome?"}
    C -->|Ambiguous| U
    C -->|Contradiction| B["Record boundary"]
    B --> H
    C -->|Support| S["Local skill candidate"]
    S --> R["Independent replay"]
    R -->|Counterexample| B
    R -->|Pass| L["Scoped reuse"]
```

A future local learning loop would run as follows.

1. **Capture a permitted observation.** Record the goal, relevant state and outcome under the owner’s policy. A process exit code gives a weak signal. An empty suite might also exit successfully.
2. **Make a prediction before acting.** Specify the intervention, comparison, expected outcome, exclusions and conditions that would count as failure. Preserve inconclusive runs.
3. **Delegate within limits.** The planner works backwards from an unmet goal to skills whose predicted effects could satisfy it. It filters by scope, permissions and resource limits before ranking. An agent receives only the inputs and capabilities needed for one action. A separate check evaluates the resulting state.
4. **Generalize cautiously.** Compare successful traces, replace varying inputs with typed parameters and look for counterexamples. A reusable skill carries preconditions, ordered steps, expected effects, limits and a verification procedure. Work on [program transformations](https://arxiv.org/abs/1608.09000) and [library learning](https://arxiv.org/abs/2211.16605) provides starting points for extracting such patterns.
5. **Test the composition.** Check that the output of one skill meets the next skill’s requirements. Test the whole sequence for conflicting writes, order effects and regressions. Retain a baseline search path when irrelevant skills consume the budget.

For actions with external effects, the owner must be able to inspect the proposal and withhold authorization. Uncertainty can justify another test, narrower scope or abstention. A high confidence score never expands an agent’s permissions.

## 4. A causal test of duplicate delivery

Suppose a receiver stores an event and the acknowledgement is lost. The sender retries. The [local trial](../../core/world-model/trial.py) compares appending every delivery with inserting under a unique delivery key in a single in-memory database. Only the evaluator knows the logical identities of the events. It checks the expected and observed multisets of items, so two different intentions to record the same item must both survive.

| Case | Delivery pattern | Append | Unique key |
|---|---|---|---|
| `single` | One intent delivered once | Pass | Pass |
| `retry` | One intent, same key twice | Fail | Pass |
| `different-intents` | Same item, distinct intents and keys | Pass | Pass |
| `reused-key` | Different intents share a key | Pass | Fail |
| `unstable-key` | One intent retried with a new key | Fail | Fail |

Within each row the starting state and delivery trace are fixed. Changing the storage policy prevents a duplicate in the retry case and loses an event in the reused-key case. This bounded comparison exposes two conditions. Each intent must keep one stable key, and distinct intents must have distinct keys within the relevant scope. The experiment encodes these hypotheses explicitly. It does not discover them autonomously.

A future planner could propose this skill to a field survey application that uploads observations after a period offline. It must first establish whether two devices can issue the same local ID. A test with a second device could reject the proposal before anyone loses data. This would be a useful transfer of a causal condition across applications. An atomic insert alone says nothing about an external notification, a second store or recovery after every possible failure.

## 5. A shared graph across independent machines

A global graph can emerge from overlapping local views. Each person keeps a private graph. Teams may run restricted catalogues. Independent public mirrors distribute reusable records. A node subscribes to selected topics and fetches only relevant versions and dependencies. It can answer familiar questions during a network outage. The current prototypes exchange files locally. The protocol below is a design for future interoperability.

A proposed public record includes a versioned identifier, scope, a claim or bounded recipe, expected effects, exclusions, evidence links, a reproduction method, provenance, reuse rights and references to earlier versions. A contributor might publish a synthetic probe while keeping the original project and conversation private. The recipient checks the record, tests it on new inputs and may return a counterexample under separate consent.

**Replication and judgment have different rules.** Peers can merge immutable records by set union, ignoring duplicate deliveries. Given the same accepted records, replicas can reconstruct the same history regardless of arrival order. A withdrawal adds a record referencing the withdrawn version. The active status of a skill may then change. Each node recalculates its own judgment from available evidence and local policy. This separation follows the distinction between accumulating facts and revising conclusions discussed in [Keeping CALM](https://arxiv.org/abs/1901.01930).

A disconnected node might miss a withdrawal. For consequential actions, require fresh evidence or explicit review. A withdrawn version can remain on third-party machines indefinitely. The safest way to protect a sensitive method is to keep it private. Even a sequence of operation names or a pattern of requests can disclose information.

The network must tolerate copied evidence, malicious submissions and concentrated control. Signed records could establish who issued a statement. Independent tests establish whether it works in a given context. Count separate evidence lineages, inspect shared dependencies and keep dissent visible. Treat imported material as data. Execute only locally permitted operations with bounded resources.

Publishing a claim, using an external model and volunteering compute are three separate, default-off choices. A volunteer node could run a synthetic public test under its own resource limits. No remote party should receive a general right to run code on that machine.

The [MIT license](../../LICENSE) allows others to maintain independent implementations and commercial variants under its notice conditions. Practical independence also needs portable snapshots, public compatibility tests, multiple maintainers and a way to change discovery services without losing local work. A useful governance test is to disconnect the largest mirror and ask an unaffiliated team to restore a working node from an independently maintained copy.

## 6. What the prototypes measure

The duplicate-delivery trial illustrates why a claim needs a scope. The following native examples run on ordinary CPUs with Python 3.10 or newer. Run them from the repository root.

```sh
python -B scripts/orchestration_demo.py --check
python -B core/world-model/trial.py
python -B research/experiments/skill-transfer/graph.py demo
cd research/experiments/skill-transfer/lab
python -B experiment.py
python -B robustness.py
```

### Can a change in evidence alter the next step?

In the [catalogue demonstration](../../core/orchestration/README.md), an identifier such as `007` needs its leading zeros. A quantity permits a different representation. A local check can record an objection to a formatter under one role. When the role of a new field becomes known, the planner can use that objection to reconsider its proposed action. The skill definitions and the rule for applying evidence are supplied by the developer.

Two controls matter. Give a fixed procedure the same objection to isolate the benefit of remembering a mistake. Separately change the available source of a required fact and ask whether the planner finds a compatible route without a routing edit. Finding a route and verifying its effect are different outcomes. These public cases cannot establish generalization, lower model expenditure or a benefit for a second person.

### Can two peers exchange a useful correction?

In the [exchange demo](../experiments/skill-transfer/graph.py), one peer searches sequences of up to three distinct steps chosen from four operations. It learns to convert Persian and Arabic digits and remove spaces. Another peer finds an identifier in which a space carries meaning. It returns the operation names, format version and a failure verdict. The author’s new local probe reproduces the failure and the recipe enters review. The peers use separate in-memory databases in one process. No live registry or authenticated exchange is involved.

### Can experience accelerate search?

The separate [transfer experiment](../experiments/skill-transfer/lab/README.md) represents six contributors and a recipient with one personal skill. A triple of operations becomes a candidate when it occurs in two distinct successful programs locally. Two simulated contributors must report that triple for the registry to offer it. The lab and the exchange demo use different packet formats. The solver searches for a program of at most six primitive steps matching four visible examples. The first match faces 16 hidden inputs. Applying a triple costs three primitive operations on the example vector. The table reports correct solutions with a limit of 600 operations per task.

| Available knowledge | Familiar combinations / 30 | Unrelated / 30 | Unsupported / 6 | Total / 66 |
|---|---:|---:|---:|---:|
| 14 primitives alone | 0 | 3 | 0 | 3 |
| Personal experience | 2 | 2 | 0 | 4 |
| With three contributors | 12 | 1 | 0 | 13 |
| With six contributors | 23 | 1 | 0 | 24 |

Relative to the personal library, the last condition gained 21 solutions and lost one. It stopped without a match on 38 tasks and failed the hidden check on four. The [trial log](../experiments/skill-transfer/lab/results/trials.csv) retains both outcomes and abstentions. The [full results](../experiments/skill-transfer/lab/results/summary.csv) also show that at 1,500 operations unrelated successes fell from 11 to 3. Relevant shortcuts can help exploration while irrelevant ones exhaust the search budget.

In [exploratory checks](../experiments/skill-transfer/lab/results/secondary.json) designed after the first run, excluding seven tasks with repeated outputs on a finite probe left 17 shared and three personal successes out of 59. Twenty shuffled libraries solved three to eight tasks out of 66. The generator deliberately reuses patterns. The task set supplies no estimate of how frequently these patterns occur in real work. None of the conditions called a language model, and the operation budget excludes learning and distribution costs.

## 7. Testing progress toward general intelligence

Our proposed pilot compares the existing workflow, a personal graph and a personal graph with shared knowledge. Freeze the shared library after 0, 100 and 500 eligible verified experiences. Pre-register fresh tasks, keep related repositories and future revisions out of training, randomize execution order and restore identical initial states. Equalize permissions, compute limits and access to optional model assistance.

**Independent success** requires correct completion, hidden checks passed, no regression, no human help after assignment, no model calls and no unauthorized disclosure. Divide by every assigned task, including abandoned attempts. Separately report overall correctness, the fraction using any model and paired differences with uncertainty estimated across repository families. Include models used in interpreting requests, planning and evaluation.

Against the personal branch at 500 verified experiences, a proposed first threshold is a gain of at least ten percentage points in independent success and a ten-point decline in tasks using any model. Against each of the two baselines, limit the decline in overall correctness to two percentage points and growth in total cost per correct result to 10%. Stop on any unauthorized disclosure. Require a credible trend across checkpoints and publish failures by domain. The [scorecard](../experiments/skill-transfer/lab/pilot.py) computes descriptive measures. Statistical inference and full cost accounting remain separate work.

Track CPU and GPU time, human review, network traffic and the cost of collecting, testing and serving records across all participating machines. Amortize shared costs over observed reuses. Measure energy directly where feasible and label missing measurements unknown. Voluntary computing has a real cost even when a central operator pays no bill.

A simple break-even check makes this accounting concrete. Let $F$ be the one-time cost of preparing a skill, $b$ the cost of solving a comparable task from scratch, and $r$ the average cost per reuse, including failed retrieval and fallback. In common units at matched quality, $n$ uses save resources only when $n(b-r)>F$. If $r$ reaches $b$, more copies cannot rescue the economics.

Compare against a simple answer cache, shuffled skills, disabled composition and removal of counterevidence from an isolated evaluation copy. Test transfer to unfamiliar domains under a fixed allowance of new examples. Can a node recognize a missing precondition, request a discriminating experiment and revise its plan? Measuring [skill acquisition](https://arxiv.org/abs/1911.01547) and [compositional learning](https://arxiv.org/abs/2006.08381) is more informative for this goal than counting stored facts. Success on one benchmark cannot establish general intelligence.

## 8. Open problems and invitation

When can two procedures expressed in different languages count as the same skill? How can reviewers establish that two reproductions are independent while learning little about their authors? At what reuse rate does verification cost more than solving a task again?

We invite contributors to make a claim easier to challenge. A language community can supply two examples that look equivalent to outsiders but require different actions. A systems engineer can test whether two replicas preserve conflicting evidence delivered in opposite orders. A researcher can preregister a workload that defeats the shared library. A maintainer can reproduce a release without contacting its original host.

Such results would tell us whether people can share the benefits of machine intelligence while retaining the freedom to question its conclusions and the means to build alternatives. [Join the work](../../CONTRIBUTING.md) with an invented example, a replication or a design objection.

## 9. Research foundations

1. Chollet (2019). [On the Measure of Intelligence](https://arxiv.org/abs/1911.01547).
2. Ha and Schmidhuber (2018). [World Models](https://arxiv.org/abs/1803.10122).
3. Rolim et al. (2016 preprint). [Learning Syntactic Program Transformations from Examples](https://arxiv.org/abs/1608.09000).
4. Ellis et al. (2020 preprint). [DreamCoder](https://arxiv.org/abs/2006.08381).
5. Bowers et al. (2023). [Top-Down Synthesis for Library Learning](https://arxiv.org/abs/2211.16605).
6. Hellerstein and Alvaro (2019). [Keeping CALM](https://arxiv.org/abs/1901.01930).

These papers motivate individual research questions. The measurements in Sections 4 and 6 come from the experiments in this repository.
