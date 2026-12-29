# From research to the application

[Status](STATUS.md) · [Task board](TASKS.md) · [What we learned](../research/FINDINGS.md) · [Experiment records](../research/records/README.md) · [Design 3.0](V3.md)

**A result in a study is not a feature.** This page shows, for each ability of the brain, what an experiment found, what the application does today and which task closes the gap. State of 29 December 2026.

*Runs* means that a person can use it with an ordinary command and that a test covers it. The experiments used synthetic stories and simulated checkers. Read their limits before relying on a result.

| Ability | What the research found | In the application | Next task |
|---|---|---|---|
| Read a text into relations | The kinship reader works on its own kind of text. [No learned reader for code works](../research/FINDINGS.md#code-readers) | **Partly.** `read` calls a local [ERGT](https://github.com/jalaljafari2009/ERGT) install. No ready wrapper or checkpoint is supplied | [T28](TASKS.md) |
| Remember after a restart | [Exact](../research/FINDINGS.md#memory) for stored events and rules. Memory inside the weights repaired nothing | **Runs.** The [world journal](../core/orchestration/world.py) | |
| Show what an answer rests on | Tracing an answer to its claims works. It chose questions no better than [a simple list](../research/records/brain-01.3/README.md) | **Runs.** `ask` names every relation and rule it used, who confirmed or taught it, and on which story | |
| Learn a rule without training | [Works](../research/records/learn02/README.md) when several checked answers are compared | **Partly.** A person teaches the rule with `teach`. The application does not derive it from answers | [T37](TASKS.md) |
| Ask one good question | [One question can help other families later](../research/records/brain-01.4/README.md). Choosing which rule to ask for [did not beat frequency](../research/records/learn02b/README.md) | **Partly.** `ask` lists the missing rule. `draft` prepares the question, with the plain frequency choice beside it. `pursue` asks it once within a budget. Nobody is contacted | [T36](TASKS.md) |
| Accept a rule only from two sources | [Stopped all 10 wrong rules](../research/records/brain-01.4/README.md) in a simulation with false replies | **Partly.** One teaching makes a rule [provisional](specifications/reader-port.md#provisional-and-confirmed), and `ask` says so but still uses it. A second independent origin confirms it. Names are not verified | [T37](TASKS.md) |
| Repair a wrong lesson | [Helps while replies are true](../research/records/brain-01.9/README.md), and harms when one wrong checker gives every reply | **Partly.** A person can [challenge](specifications/reader-port.md#challenge-a-rule) a rule. It is held, the challenge is remembered and nothing is overwritten. The application proposes no better rule | [T38](TASKS.md) |
| Withdraw by origin | [0 of 16 rules survived, against 16 of 16 by name](../research/records/brain-01.5/README.md) | **Runs.** `withdraw --story` and `withdraw --reference` take renamed copies and taught rules with them. A reworded copy is not recognized | |
| Plan several steps | A script or a person chose the order in most studies | **Partly.** The planner takes one permitted step and replans. `pursue` uses it to follow one question through `ask` and `draft`, one step per call. It never teaches | [T39](TASKS.md) |
| Start with useful knowledge | [Measured on invented families](../research/benchmarks/family-rules-1/README.md): the default rules gave no wrong answer and answered 129 of 3,000 questions. The optional group answers more and is wrong in some blended families | **Partly.** `install` adds [a package of family rules](specifications/reader-port.md#install-a-package-of-rules). There is no package for another field | [T40](TASKS.md) |
| Share between people | [Not tested between independent people](../research/FINDINGS.md#sharing-between-users) | **Partly.** `share` and `receive` carry [one rule in a file](specifications/shared-rule.md), and the sender can take it back. A received rule stays provisional until the receiver has a check of their own. No signatures and no network, and not yet tried between two people | [T48, T14, T15](TASKS.md) |
| Notice a late copy that claims a new origin | [Only a check outside the store noticed it](../research/records/parallel-01/README.md) | **Runs.** The copy is [on hold](specifications/evidence-and-flow.md#copies-on-hold), and no answer rests on it until the owner releases it. A reworded copy is not recognized | |
| Stay fast with many records | [Measured with 100,000 invented records](../research/benchmarks/world-index-1/README.md): one question takes 79 ms instead of 316 s, with the same answers | **Partly.** `ask`, `confirm`, `teach`, `challenge`, `withdraw`, `release` and `share` use [the index](../core/orchestration/index.py). `pursue`, `install`, `receive` and a `draft` without an answer still read everything, and so does a change to a source that most rules rest on | [T45, T46](TASKS.md) |

## Rules for moving a result

1. **Connect what was tested**, not a stronger version of it. Give the study in the pull request.
2. **Keep the failure too.** If a study shows harm, the test in the application must contain that case.
3. **Show it through a command**, in a new process, with a restart and a withdrawal.
4. **A person decides.** No learned rule changes a decision without a visible origin and a way to take it back.
5. A change that can write a lasting rule needs two independent origins of checking. [One is all we have today](../research/FINDINGS.md#challenge-and-repair), so automatic promotion stays off.

## Questions still under study

A starting set of rules, exchange between independent people, a second independent checker and more than 100,000 records have no result yet. [Parallel-01](../research/records/parallel-01/README.md) tried exchange and two checkers in simulation only. They will appear in the [records](../research/records/README.md), whatever the outcome.
