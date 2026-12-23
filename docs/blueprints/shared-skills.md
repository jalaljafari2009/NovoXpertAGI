# Personal world model and a shared skill library

[Orchestration plan](../ORCHESTRATION_PLAN.md) · [Architecture](../architecture/README.md) · [Technical paper](../../research/papers/architecture.md) · [Lab](../../research/experiments/skill-transfer/lab/README.md) · [Pilot](../../research/benchmarks/README.md)

**Shared skills · Product design, architecture and initial experiment · Build and test plan, 21 December 2026**

> **Relation to design 3.0.** This is the product blueprint of 21 December 2026. Its experiment results and pilot proposal stay as written. [Design 3.0](../DESIGN_3.md) now sets the direction. It starts with recurring software faults and three editor actions ([section 3](../DESIGN_3.md#3-the-first-useful-session)), and its unit of exchange is a guarded lesson with an exception and a counterexample, which may exist before any runnable recipe ([section 7](../DESIGN_3.md#7-how-experience-becomes-a-skill)). [V3.md](../V3.md) tracks what is built.

A project can offer a tested method to another person. The recipient decides whether the method should change the next step in a local plan. The owner decides what stays on their device, what is published and what work is sent to an external model.

Sections 2–5 cover system design, sections 6–7 evidence and limitations, and sections 8–10 the pilot, economics and execution plan.

## 1. Summary

### Testable hypothesis

As related, composable experience grows, the share of new tasks solved correctly without calling a language model and without human help should increase. The condition for continued investment is maintaining quality and controlling total cost.

### Correct solves in a synthetic experiment with 66 tasks

| Arm | Correct solves |
|---|---|
| Base operations | 3 |
| Personal experience | 4 |
| With contributions from three environments | 13 |
| **With contributions from six environments** | **24** |

All arms ran without a language model. Each stage counted its own base operations against the budget. The sample was limited to problems solved by composing operations over text.

### What is not yet proven

This experiment shows that related skills can shorten a search. It says nothing about real token savings, user behavior, removing the language model from general programming, or eliminating the need for compute infrastructure.

### Proposed first market

Python teams with repetitive validation and data-cleaning rules, executable tests and restrictions on code leaving their environment. The same group can use impact analysis and local test selection from day one without joining a network.

## 2. Architecture: three levels of knowledge under the owner's independent control

The three levels below describe audiences for information. Each owner imports selected records and evaluates them locally. Private permissions always take precedence over received proposals.

```mermaid
flowchart TD
    A["Private evidence on A"] --> P["A reviews a synthetic example"]
    B["Private evidence on B"] --> Q["B reviews an objection"]
    P -->|Approved| R["Team or public catalogue"]
    Q -->|Approved| R
    R --> K["Receiver checks scope and terms"]
    K --> T["Local replay"]
    T -->|Supported| C["Candidate for local binding"]
    T -->|Contradicted| H["Keep objection"]
```

| Level | Local or shared assets | Default behavior |
|---|---|---|
| **Personal** | The full graph of code, files, errors, tests, decision history and user rules. | Offline by default. The user can opt out of both contributing and receiving. |
| **Team** | Approved packages for an organization or group. An internal repository with an administrator and its own policy. | The right to publish publicly is evaluated separately. Team membership does not grant permission for public release. |
| **Public** | General rules, bounded transformations, synthetic data, counterexamples, publisher identity and license of use. | A mirrorable catalog that can be transferred as files. Each receiver evaluates packages independently. |

> **Service exit test.** If all of the operator's servers are shut down, the user must still be able to open the personal graph, use local skills they trust and are permitted to use, recover the work state and export it to a documented format. Risky packages with unknown provenance are not activated.

## 3. Local core: from a code change to a skill that runs again

The owner supplies a goal and a success test. Three local views turn them into an executable choice. A **world and evidence graph** holds observations, conflicting reports and predicted effects. A **capability graph** connects each missing condition to reviewed skills that could supply it. A **temporary execution plan** orders the useful steps for one decision. The core checks scope, grants and cost before ranking alternatives. The dispatcher assigns a permitted action to a local binding. A failed check keeps the evidence and invalidates dependent work.

In the [offline catalogue example](../../core/orchestration/README.md), the same digit string may denote a quantity or a permanent identifier. Reading the field role can change the next action. Losing the right to format it should stop the work even if a worker is available. These are synthetic checks of a small mechanism. The following product requirements extend beyond the demonstration.

| Step | Data and action | Acceptance condition |
|---|---|---|
| **Observation** | A snapshot of the work version, function–test relationships, reproducible errors, and the owner's goal and limits. | Valid evidence is kept separate from a report or an agent's guess. |
| **Prediction** | Required facts, conditions to maintain, resources read and written, expected effect, side risks and a check that can reject the hypothesis. | Recorded before the experiment. The candidate result is not attributed to the original version. |
| **Execution and measurement** | Compare two identical versions that differ by one change, with the same guard tests, in a separate environment without network access. | Keep counterexamples too. Co-occurrence of events does not establish a cause. |
| **Skill extraction** | From several approved fixes, separate the shared transformation and turn the variable part into a typed parameter. | Only bounded commands available on the host are used. Unknown data stays local. |
| **Composition** | The output condition of the first skill must satisfy the input of the second. Also measure reverse order, interference and cost. | If evidence is insufficient, defer to a more reliable tool or to owner review. |
| **Feedback** | Measure each skill's benefit by task family, version, cost and side failures on the device. | Weights affect search priority. No score lifts an access restriction. |

### What is recorded in the graph?

Nodes include goals, code versions, constraints, skills, agents and tests. Edges show dependency, requirement, effect, conflict and verification result. Each claim has a source, a version, a validity scope and a path to withdrawal. When a dependency changes, related claims are flagged for retesting.

### Example: a change in invoice calculation

To reject negative quantities, compare running the new condition against the previous version. In this example, a quantity of zero must remain valid. If a second skill changes rounding, four runs are needed: no change, only the first, only the second, and both together. If order matters, the reverse order is also measured separately.

> **Scope of a causal claim.** A reproducible effect in one version, with specific inputs and a specific environment, is evidence only within that same scope. To generalize it, retest it on independent repositories and boundary inputs. Without a controlled experiment, keep the relationship labeled as a hypothesis.

## 4. Protocol: what exactly does a user publish?

A skill package describes a recipe composed of several bounded operations, together with the information needed to evaluate it. The package below is a design sample for the future product. The separate text exchange demo uses only three fields (see [Exchange boundary](../specifications/README.md)).

```json
{
  "schema": "skill.v1", "id": "text.label", "revision": 3,
  "input": "text", "output": "text", "requires": ["text.v1"],
  "ops": ["collapse", "casefold", "dash_spaces"],
  "effect": "normalize-label", "limits": {"steps": 3, "network": false},
  "examples": [{"in": " A   B ", "out": "a-b"}],
  "exclude": ["case_sensitive_id"], "writes": [],
  "origin": "reviewed-synthetic", "license": "<declared-by-author>",
  "publisher": "<approved-issuer>", "replaces": 2
}
```

Values between angle brackets are placeholders. Until provenance, license and a valid publisher are recorded, the package is not distributable. The receiver supplies its own tests, chooses a verifier revision and resolves every operation to an authorized local binding. The sample contains no reusable grant, executable worker or live plan.

1. **Local extraction.** Names, free text, real data, paths, keys, conversation traces, error messages and private vectors are removed from the publication format. Business constants and proprietary thresholds are not publishable by default.
2. **Publication approval.** The owner sees the permitted final content, the target community, the license and the history of publication to the same target. A public release can create copies that cannot later be fully deleted.
3. **Bounded sending.** The recipient receives only that package and has no right to read the repository. Consent to share knowledge, to donate processing and to use a cloud model are three independent choices, all off at the start.
4. **Bounded receiving.** Check version, language, provenance, size limit and number of operations. Executable files, terminal commands, arbitrary paths and fetching new dependencies from the network are not accepted in the skill language.

Even a composition of several permitted operations can reveal a business method. For sensitive data, a "personal only" option must always be available.

## 5. Trust: how does a skill leave quarantine?

The shared catalog's job is to discover and transfer versions. The authority to actually run a skill stays on the project owner's device. A package that one member proposes is, for every other member, untrusted input at first.

| Stage | Entry control | Stop or exit condition |
|---|---|---|
| **Local proposal** | Solve history, positive and negative tests, boundary samples and a resource estimate are reviewed. | If provenance or the right to share is unknown, the package does not leave the project. |
| **Independent review** | Two environments with independent data and tests, within one compatible family, reproduce the result. | This is the initial threshold for entering the experimental catalog. Account count does not equal independence. |
| **Experimental release** | Record keeper approval, version identifier, authenticity information and withdrawal status. Record the scope of use and known incompatibilities. | Verifying a publisher's identity does not replace evaluating correctness and scope. |
| **Suggestion mode** | The receiver compares the package output with the current path. The result stays in a separate environment, and any real change needs permission. | If errors, latency or requests for extra access increase, the package is paused. |
| **Local activation** | Meaningful improvement in the task family, passing guard tests and respecting access rights. | Approval applies to the exact version only. A skill that changes code still needs owner approval. |
| **Withdrawal and repair** | An untrusted version is paused and all dependent compositions are identified. Revert to the latest trusted version where permitted. | The local rejection list and results history are preserved. Recall of every public copy is not guaranteed. |

### Deployment to start

A versioned catalog, which an organization can host itself, and manual installation are sufficient. For the authenticity and freshness of releases, evaluate [TUF](https://theupdateframework.io/). Federated learning based on model weight updates is not a required part of the first phase. Sharing raw updates also carries a risk of information disclosure.

> **Failure testing before release.** Introduce packages with extra data, withdrawn versions, duplicate votes, over-budget consumption and incompatible skills into the test environment. None of them should change the project. The user must see the exact reason for the stop and the list of dependent changes.

References: TUF (update metadata) · NIST (privacy in federated learning).

## 6. Experiment: whose experience helped whom?

Six synthetic environments each have six solved programs. The separate receiver knows only one personal pattern. Every three-operation sequence repeated in two different local solutions becomes a candidate. For a shared offering, two environments must report the same composition.

| Arm | Composite | Unrelated | Out of scope | Total solved | Stopped | Error |
|---|---:|---:|---:|---:|---:|---:|
| **14 base operations only** | 0 | 3 | 0 | 3 | 57 | 6 |
| **Personal experience only** | 2 | 2 | 0 | 4 | 57 | 5 |
| **With three contributors** | 12 | 1 | 0 | 13 | 48 | 5 |
| **With six contributors** | 23 | 1 | 0 | 24 | 38 | 4 |

Each row has 30 composite tasks, 30 unrelated tasks and 6 tasks beyond the language's capability. "Error" means the program matched the visible examples but failed the hidden test. Stops and errors both remain in the denominator of 66.

### A fair comparison in this experiment

The solver sees four input–output pairs. The first program consistent with them is measured against 16 hidden inputs. Each program is capped at six base operations. Each application of a command to the vector of examples costs one unit, so a three-step skill consumes three units. This metric does not measure processor time or the cost of extracting skills.

| Operation cap | Base | Personal | Three environments | Six environments |
|---:|---:|---:|---:|---:|
| 100 | 0 | 0 | 1 | 1 |
| 300 | 1 | 3 | 6 | 6 |
| 600 | 3 | 4 | 13 | 24 |
| 1500 | 12 | 17 | 17 | 32 |

> **21 new successes and one lost success.** At a cap of 600 operations, three of the four personal solutions were retained. The net result with six environments was 20 more solves. On unrelated tasks, adding skills reduced the solve count from two to one. At the 1500 cap, the same indicator fell from eleven to three.

For a product, the library should be selected per task, and a fixed share of the budget should be reserved for a path without shared skills. This change has not yet been implemented in the experiment.

## 7. Controls: limits of the evidence

### Is composing skills actually effective?

The experiments in this section were designed after observing the first result. Their goal is to measure how sensitive the result is to the way the data was built and the way skills were selected. They do not replace an independent test on real projects.

### An example with two skills

The first skill collapses extra spaces, normalizes letter case and puts a hyphen between words. The second skill converts Persian and Arabic-Indic digits to ASCII digits and removes thousands separators and spaces. On the first problem, neither skill alone produced a solution. With both, a solution was found within 300 operations.

| Intervention | Information the test designer chose | Correct solves |
|---|---|---:|
| **Neither** | No prepared composition was available. | 0 of 30 |
| **First only** | Only the first three operations of the target program were offered, as one skill. | 8 of 30 |
| **Second only** | Only the last three operations of the target program were offered, as one skill. | 8 of 30 |
| **Both together** | Both related skills were offered. 15 cases were solved only in this condition. | 29 of 30 |

Here the experiment designer knows the answer and selects the two correct skills. That advantage does not exist in normal use. The system with all six skills, without knowing the correct pair, solved 23 of the same 30 problems.

### Random control and removal of similar samples

Keeping the personal skill fixed, we shuffled the operations of the five other skills 20 times. The mean number of solves was 5.05, with a range of 3 to 8 out of 66. In a separate check, removing seven cases whose outputs duplicated others on the checked inputs brought the result to 3 personal solves and 17 shared solves out of 59. Equality on several inputs does not establish that two functions are equal in general.

> **Design limitation.** Frequent families were deliberately placed in the history and in the composite exercises. This evidence only shows that related patterns in a repetitive family help a bounded search. The following research provides further background on learning transformations and building program libraries.

References: Refazer (Microsoft) · Stitch (abstraction learning) · DreamCoder (program learning).

## 8. Pilot: what result is sufficient to continue?

The initial proposal for an exploratory pilot is 10 volunteer teams, 20 independent repository families and 300 real tasks. Before running it, fix the task list, baseline, budget and criteria. For a conclusive result, choose the sample size based on the dispersion among repositories.

```text
solo_rate  = verified_tasks_without_model_or_human_help / assigned_tasks
model_rate = tasks_with_any_local_or_remote_model_call / assigned_tasks
delta_pp   = 100 * (shared_rate - personal_rate)
```

An independent solve requires passing the hidden test, no regression in existing capabilities, and completing the task without a stop, human help, a model call or unauthorized data egress. Every assigned task, including referrals and failures, remains in the denominator.

1. **Three paired runs per task.** Run the current workflow, the fixed personal core, and the same core with shared skills, on separate copies and in random order. Time, hardware, the model permitted for help and the access level must be equal. No branch sees another branch's answer.
2. **Growth test with experience.** Freeze the library at zero, 100 and 500 related verified experiences. Run each version on the same held-out set, with fresh memory and without feedback from the hidden test. Projects with a shared origin, copies, and the future history of each repository must not enter training.
3. **The whole path from request to approval.** Model use for understanding the request, tool selection, code generation, judging and review are all counted. Record every human intervention after assignment. Record model use and the cost of extraction, evaluation and library maintenance separately, and amortize them over the number of uses.

| Proposed threshold | Decision before expansion |
|---|---|
| **Independence and dependency** | Compared with the personal branch, the independent solve share rises by at least 10 percentage points and the share of tasks using any model falls by at least 10 percentage points. |
| **Quality and cost** | Total correctness drops by at most 2 percentage points, and total cost per correct solve grows by at most 10% against both baselines. |
| **Immediate stop** | Any unauthorized data egress or license violation stops the experiment. If one family declines, publishing for that family stops. |

Report paired differences with 95% confidence intervals using resampling over repository families. If the intervals are compatible with an unacceptable decline, or the growth trend is unclear, do not widen the scope. The accompanying script provides descriptive statistics only.

## 9. Engineering: what does our own core learn?

We keep decision logic, evidence validation, skill composition and enforcement of the user's permissions in our own code. The database, language parsers, test tools and executors sit behind replaceable interfaces.

| Component | Tools and data | Logic under the project's control |
|---|---|---|
| **Project state** | Python and SQLite for local events and node and edge tables. Syntax-tree parsing and test reports. | Stable identity, version, evidence provenance, state reconstruction, and invalidating evidence after a file or dependency changes. |
| **Effect model** | A permitted Git version and a bounded execution environment. Recording the before-snapshot, the changed variable and the outcome. | Distinguishing observation from intervention, recording preconditions and counterexamples, narrowing the scope of a causal claim. |
| **Skill extraction** | Aligning repeated successful paths and syntax-tree differences in verified changes. | Typed generalization, aggregating similar patterns, cost estimation and limiting the power of the transformation language. |
| **Planner** | Search from the goal back to missing conditions and compare candidate routes from the current state. | Rejecting unavailable capabilities, predicting effects and cost, recording why a route is chosen and revising affected steps. |
| **Dispatch** | A local binding for an approved operation, solver or optional model. | Recheck grants, cost and plan revision. Assign one scoped step and verify the result separately before accepting its effect. |
| **Knowledge transfer** | A versioned catalog, local memory, and an organizational or public repository. | Consent rules, compatibility testing, local trust, dependency withdrawal and the ability to leave the service. |

### Skill selection on the device

For each skill, record the task family, environment version, and number of successes and failures in an independent test. To start, the smoothed success estimate is the number of successes plus one, divided by the total number of tests plus two. This estimate is only for ranking permitted candidates.

### How does the network learn new compositions?

Each public node has a skill identity and version. Edges such as "requires", "composes with" and "is incompatible with" are published with independent evidence and a validity scope. When several receivers successfully reproduce a new chain, that chain, with separate consent, becomes a candidate for a higher-level skill. Conflicting versions remain separate until tested.

> **Proposed decision rule.** After the permission and compatibility filter, weigh the expected benefit of each path from the value of a correct solve, execution time, review cost and the loss from failure. For a new composition, do not infer the probability of success from the product of its components' scores. Test the composition itself separately.

## 10. Roadmap: personal tool first, then a volunteer network

This original product pilot describes a possible rollout after the relevant [engineering gates](../ORCHESTRATION_PLAN.md) pass. Its weeks count from the start of the pilot. Each stage depends on evidence from the previous one. The initial market is data transformation and validation in Python projects with automated tests.

| Period | Team output | Condition for the next stage |
|---|---|---|
| **Weeks 1–3** | A local tool for observing the impact of changes and the related tests. Recording verified solves and failures with user consent. | With the network fully disconnected, state recovery and export of user data must work. |
| **Weeks 4–6** | A bounded solver, extraction of frequent operations, hypothesis testing and displaying proposals on a separate copy. | At least one new task is solved by composing two earlier skills, confirmed by an independent test. |
| **Weeks 7–9** | Manual sharing between two volunteer teams. Package preview, target approval, the option to reject, withdrawal and independent review. | Without access to the first team's files, the second team reproduces the result on a new problem. |
| **Weeks 10–12** | Prepare the paired pilot, define the baseline, record groups and costs, limited runs and a consent audit. | If recording quality or repository diversity is insufficient, sample collection continues. |
| **After the pilot** | If the criteria are met, add a mirrorable public catalog, independent repositories and volunteer evaluation. | Before adding any new language or domain, repeat the transfer and cost experiment for that domain. |

The weeks above describe a product pilot. They are not the [90-day research proposal](../DESIGN_3.md#16-the-first-90-days) of design 3.0, which begins with a data audit. The thresholds in section 8 belong to this pilot, and the [transfer study](../../research/benchmarks/v3-transfer-v1/protocol.md) has its own margins.

### Sustainability and ownership

An offline personal edition and a portable format are how users adopt the tool. A paid product could sell private repositories, organizational access control, version retention, audit reports and support. Rights to project code remain with its owners. Each package's license is set separately, and the provenance of every dependency is recorded.

### Splitting the cost of computation

Main processing happens close to the project. The catalog only distributes versions and packages. Volunteer execution runs only on public synthetic data, with caps on time, memory and energy use and a stop button. Users' devices are not a free replacement for servers. Local work and unsuccessful evaluations must also be counted.

> **Expansion decision.** Test whether one approved skill changes a decision usefully on an independent project. If the personal tool is useful but the network does not help, keep offering the personal edition and keep the collective layer experimental until the cause of the decline is clear.
