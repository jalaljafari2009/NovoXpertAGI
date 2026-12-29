# Contributing to NovoXpertAGI

[Project](README.md) · [Design 3.0](docs/DESIGN_3.md) · [Governance](GOVERNANCE.md) · [Privacy](PRIVACY.md) · [How we treat each other](CODE_OF_CONDUCT.md) · [Discussions](https://github.com/jalaljafari2009/NovoXpertAGI/discussions)

A person who knows why an answer fails in their community can teach the graph something its designers missed. Bring one example in the language you know best. A proposed test, a negative result and a translation are all useful contributions.

In [design 3.0](docs/DESIGN_3.md) a node learns by finding the case where two explanations disagree. That case is the most valuable thing you can bring: a rule, a setting where it holds and a setting where it fails.

English is the working language of this repository: write issues, pull requests, documentation, code comments and commit messages in English. Examples may involve any language or script as test data, preferably written with escapes such as `\u06f1` in source files.

## Work independently, from anywhere

NovoXpertAGI is built so that contributors in any country or time zone can own one part without waiting for anyone else. Choose a `ready` task on the [task board](docs/TASKS.md), which shows what is done and what is open, or a lane in the [collaboration guide](docs/COLLABORATION.md). Change it through its contract and run its own tests offline.

### How work is assigned and accepted

1. **Ask first.** Open an issue that names the task ID. For an idea that is not on the board, describe it in an issue.
2. **The project owner assigns the issue.** Development follows the project plan, so please start after the assignment. A pull request without an assigned issue may be closed or turned into a proposal.
3. **Work in your own fork** and send a pull request that names the issue. You need no special access. Members with write access may use a topic branch here instead.
4. **Only the project owner merges into `main`.** GitHub enforces this. An approval by another member is a welcome review and does not merge anything.

Bug reports, reviews, replications and questions need no assignment.

## Reproduce a decision in minutes

Run `python -B applications/cli/v3.py check`. Two receipts fit both one charge and two, so the program stops and names the next observation. Add `--execute --implementation none` to see the balance settle it. The reader here is a labelled test double, and [no ERGT reader for code exists yet](docs/V3.md).

Then run `python -B scripts/orchestration_demo.py --trace`. Explain why `042` changes for a count and stays intact for an identifier. Propose one invented case that should change a decision and one that must remain unaffected. A missing condition is a useful contribution even if you cannot write a checker. For code, follow the [engineering plan](docs/ORCHESTRATION_PLAN.md) and [source map](docs/architecture/SOURCE_MAP.md). Keep third-party packages optional and retain previous findings.

## Choose a first question

| Background | A manageable first contribution |
|---|---|
| Education or local expertise | Describe two settings where the same input should lead to different actions. Invent all names and data. |
| Research or statistics | Reproduce a result on a fresh workload. Report failures, budgets and what would change your conclusion. The [100-record audit](docs/TASKS.md) will also need a second labeller. |
| Software engineering | Add a regression test for an operation that loses meaning in a different script or project. |
| Distributed systems | Specify what two peers should retain if they receive conflicting evidence in opposite orders. |
| Accessibility or translation | Make a decision or failure message understandable to someone using a screen reader or a right-to-left script. |

**Example.** A school records attendance from a device that can lose its connection. Sending the same event twice should produce one entry. Two different students might also generate separate events with the same local number on separate devices. A useful test must preserve both entries in that case. Explain which evidence distinguishes the situations.

## Submit work others can check

1. Start an issue for a task, question or proposal, and wait for the assignment before you develop. Describe the context, expected outcome, observation, uncertainty and an example that could disprove your claim. Mark simulated results clearly.
2. For code changes, branch from a clean copy. Keep the change focused and add a test. Parallel contributors can use [the worktree guide](docs/worktrees.md).
3. From the project root, run the applicable checks. Include the commands, software versions, results and checks you skipped.

   ```sh
   python -B core/world-model/trial.py
   python -B research/experiments/skill-transfer/graph.py demo
   python -B scripts/check.py
   ```

4. Inspect the diff, filenames and commit metadata for private information. Submit a pull request or offer a reviewed patch to a willing maintainer. Choose how to be credited. Contribute only material you can distribute under [MIT](LICENSE), preserving required notices.
5. Reviewers should try an independent case, identify the limits of the claim and document unresolved disagreement. Critique the evidence and treat people with respect.

For sensitive findings, use [private reporting guidance](SECURITY.md).
