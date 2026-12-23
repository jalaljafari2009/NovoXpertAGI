# Twelve parallel worktrees for NovoXpertAGI

[Overview](../README.md) · [Current orchestration plan](ORCHESTRATION_PLAN.md) · [Evaluation tasks](CLAUDE_ROADMAP.md)

**Design 3.0 (23 December 2026).** The target is now the [full design](DESIGN_3.md), and [V3.md](V3.md) tracks what is built. The twelve branches and directories below keep their names. The reader boundary belongs to the foundation lane, and the world journal belongs to the world model lane. No lane builds the private ERGT reader. The [collaboration guide](COLLABORATION.md#twelve-contribution-routes-proposed) gives each lane its first design 3.0 task. Where pages disagree on direction, follow design 3.0 and the [status page](STATUS.md).

A **branch** names a line of commits. A **worktree** is a local checkout containing its own files, index and current branch. The twelve linked directories share one repository’s objects and references. A push can publish the branches. Every developer creates their own directories. Nothing requires all twelve groups to use the same machine.

## Create the local layout

Use Python 3.10+ and a recent Git from a trusted clone with a committed `main`. A source ZIP alone has no Git metadata. For a clone that needs updated remote refs, run `git fetch origin` first. The helper itself stays offline.

Run these commands from the main checkout. Review the printed destinations before applying the plan.

```sh
python -B scripts/worktrees.py
python -B scripts/worktrees.py --apply
git worktree list
```

The default parent is `../NovoXpertAGI-worktrees/` relative to the repository. To choose a different location, add the same `--root "../my checkouts"` argument to both helper invocations **before** creating the worktrees. Relative custom paths resolve from your current directory. Allow room for twelve working copies.

- **keep** leaves an existing matching checkout untouched, including any uncommitted changes.
- **local** checks out an existing local branch.
- **track** creates a local branch tracking a fetched branch of the same name under `origin`.
- **new** creates a local branch from local `main` or, if absent, the fetched `origin/main`. Newly created branches do not track `main`.

The plan checks the entire layout for path and checkout conflicts before creating directories. A Git or filesystem error during creation can leave a partial layout. Inspect `git worktree list`, address the reported problem and rerun the same command. The script performs no resets, updates, deletions or pushes.

## First tasks and acceptance checks

Each row names a responsibility and a proposed acceptance check. The implementation order is in the [orchestration plan](ORCHESTRATION_PLAN.md). A worktree can lag behind the integration branch. Check the base commit and preserve outstanding edits before changing anything. Run `python -B scripts/orchestration_demo.py --check` from an integrated checkout to establish the local baseline.

Coordinate changes through the same three views. The world model resolves the facts that the owner permits a task to use. The capability graph describes locally bound skills. A temporary plan selects the next authorized step. Agree on the interface before editing a shared file in `core/orchestration/`. Other workstreams should build tests and adapters against that interface.

| Local directory | Branch | First task | Acceptance check |
|---|---|---|---|
| `wt-foundation` | `feat/foundation` | Specify versioned nodes and edges | A known graph survives export and reimport with identical IDs and edge direction. |
| `wt-world-model` | `feat/world-model` | Resolve observed, disputed and unknown facts at a revision | A prediction alone cannot satisfy a requirement. A contrary observation remains visible after replay. |
| `wt-learning` | `feat/learning` | Bind an objection to context and verifier revision | It changes a matching decision while an unrelated case keeps its prior choice. |
| `wt-reasoning` | `feat/reasoning` | Find alternative producers for a missing condition | A new compatible producer changes the plan without a router edit. A cycle with no initial evidence cannot justify a plan. |
| `wt-causality` | `research/causality` | Change one dependency at a time | Compare with unchanged evidence, then with updates disabled. Record failures and the limits of each comparison. |
| `wt-agents` | `feat/agents` | Recheck authority before dispatch | A revoked step never starts. A late response to a superseded plan cannot complete the new one. |
| `wt-network` | `feat/network` | Exchange versioned records among three local peers | Reconnecting after a partition retains a conflicting report without duplicating a record. |
| `wt-privacy` | `feat/privacy` | Bind outgoing data to explicit consent | A changed packet requires fresh approval and a private test marker never leaves the machine. |
| `wt-verification` | `feat/verification` | Recheck a claim on an independent fixture | A failed local replay remains visible despite repeated positive reports. |
| `wt-benchmarks` | `research/benchmarks` | Freeze matched routing cases | Report planning success, verified outcomes, abstentions, model use and cost separately for each arm. |
| `wt-desktop` | `feat/desktop` | Show why the next step changed | A user can inspect the unmet condition, evidence, planned effect and stop reason and decline sharing offline. |
| `wt-papers` | `docs/research-papers` | Document an experiment for independent replication | The write-up names the exact fixture, command, result and limitation, and a second reader reproduces it. |

## Working independently

Open the directory of the chosen workstream in your editor. Commit only the intended changes there. Review the diff against `main` and propose a merge through the project’s contribution process. Use synthetic fixtures and keep private data outside every checkout. A worktree provides convenient file separation. It shares Git configuration and credentials with the other checkouts and provides no security isolation.

To test the helper against disposable repositories, run the following command in the main checkout.

```sh
python -B -m unittest discover -s tests/integration -p test_worktrees.py -v
```
