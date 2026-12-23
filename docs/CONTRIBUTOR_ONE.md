# Welcome, first contributor

[Project status](STATUS.md) · [Task board](TASKS.md) · [Contributing](../CONTRIBUTING.md) · [Agent notes](../CLAUDE.md) · [Start-here issue](https://github.com/jalaljafari2009/NovoXpertAGI/issues/26)

You are the first developer to take NovoXpertAGI forward independently. This page tells you how to set up, what to read, what to build first and where to ask. The [status page](STATUS.md) is the single record of progress. Keep it current.

**The design you are building.** In [design 3.0](DESIGN_3.md) a reader builds the working geometry of each observation, a world model keeps the evidence, and a graph picks one useful next action within the owner's limits. A public seed should make a new node useful, and peers exchange tested lessons voluntarily. The reader for code and the seed do not exist yet. [Built or proposed](V3.md) shows the state of each part, and the [collaboration guide](COLLABORATION.md) describes the lanes you can own independently.

## 1. Set up and verify (about 30 minutes)

```sh
git clone https://github.com/jalaljafari2009/NovoXpertAGI.git
cd NovoXpertAGI
python -B scripts/check.py
node --test tests/editor/actions.test.cjs
```

You need Python 3.10+ with SQLite, Git and Node 22+. Desktop VS Code is needed for the editor work. Everything runs offline with no account, key or model. If a check fails on a clean clone, that is your first bug report. Record the OS, Python, Node and Git versions.

## 2. Read in this order

1. [STATUS.md](STATUS.md), what is done, measured and open.
2. [CLAUDE.md](../CLAUDE.md), the project rules. AI coding agents read it automatically.
3. [DESIGN_3.md](DESIGN_3.md), the full design, then [V3.md](V3.md) for what is built, and the one active sequence in the [roadmap](../ROADMAP.md).
4. [ORCHESTRATION_PLAN.md](ORCHESTRATION_PLAN.md), milestones M0 to M7, and the [core guide](../core/orchestration/README.md).
5. [CLAUDE_VSCODE_PLAN.md](CLAUDE_VSCODE_PLAN.md) with its E1 record, and the [extension guide](../applications/vscode/README.md).
6. [CLAUDE_ROADMAP.md](CLAUDE_ROADMAP.md) and the [frozen protocol](../research/benchmarks/skill-transfer-v1/protocol.md).

## 3. Your first three tasks

Pick any `ready` row on the [task board](TASKS.md) instead if it suits you better. The board is the current list.

**Task A · Finish E1 on your machine (first pull request, small).** Done on Windows, including the Forget modal. Still open on macOS ([T04](TASKS.md)) and Linux ([T05](TASKS.md)).
- Build the VSIX as the editor plan describes, using a locally reviewed `@vscode/vsce` 4.1.1 in a temporary folder.
- Run [host_e1.cjs](../tests/editor/host_e1.cjs) phases `first`, `other`, `restart`, `limits`, `restricted` and `v3` against fixtures made by `scripts/make_editor_demo.py`, in a fresh `--user-data-dir`.
- Answer the native **Forget Checks for Active File** modal by hand, once to cancel and once to confirm. Cancel must keep the note and confirm must remove it.
- Add one row per OS to the E1 record. Any defect needs a regression test under `tests/editor/` and the smallest fix.

**Task B · Evaluation step 2, mixed workloads at equal budget.** Done on development data in the [mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md). The list below records what was asked.
- Add `research/experiments/skill-transfer/lab/mixed_replay.py`. It reads the frozen [manifest](../research/benchmarks/skill-transfer-v1/manifest.json) and runs `solve()` from the strategy replay for `personal`, `shared_6` and `probe` on the five mixes at 600 and 1,500 operations.
- Write the results to a new versioned directory with a byte-identical `--check`, and add a test.
- Report passes, hidden failures and abstentions per mix and per cap, plus the paired difference against `personal` at 600. Losses go next to gains.
- Do not edit the manifest or the existing result files. This is development evidence only. It answers [issue #2](https://github.com/jalaljafari2009/NovoXpertAGI/issues/2).

**Task C · Design M4 before coding it.**
- Using the step 2 results, write a short proposal: scope keys, update rule, budget accounting and the best fixed rule to beat. Open it as a pull request with no implementation.
- Implementation starts after review.

## 4. Rules that protect the project

- English only in the repository. Other scripts appear as `\uXXXX` escapes in test data.
- Invented data only. No private code, prompts, transcripts, credentials or customer data.
- **Never label a locally generated test as independent.** Independent families must come from someone who did not design the policy. That cannot be you for any policy you write.
- Never regenerate frozen results to make a test pass. Find the first divergence and report the environment.
- No model calls, telemetry, cloud services, background processing, new runtime dependencies or a second planner without a reviewed proposal.
- One milestone per pull request. Include the failing example, the fix, the regression test, the documentation, the commands you ran, skipped checks, the strongest remaining counterexample and a rollback path.
- Commit as `NovoXpertAGI contributors <contributors@novoxpertagi.invalid>`, or under your own name if you want credit. Never use someone else's personal email.

## 5. How to work and when to ask

Work on a topic branch in your fork, or in the main repository if you have been added as a collaborator. Open a pull request against `main`. Run both commands from section 1 before asking for review, and update [STATUS.md](STATUS.md) in the same pull request.

Ask the project owner before merging to `main` and before any publication, release, Marketplace or signing step. Also ask before contacting users or volunteers, adding a dependency or changing the license. The owner also decides the E2 pilot. You can prepare it.

Questions go to [GitHub issues](https://github.com/jalaljafari2009/NovoXpertAGI/issues). Thank you for building this in the open.
