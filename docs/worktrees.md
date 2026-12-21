# Twelve parallel worktrees for NovoXpertAGI

[Overview](../README.md)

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

Each row proposes a first change. An available branch alone says nothing about implementation progress. Start with foundation, world model and benchmarks to agree on the evidence format and baseline.

| Local directory | Branch | First task | Acceptance check |
|---|---|---|---|
| `wt-foundation` | `feat/foundation` | Specify versioned nodes and edges | A known graph survives export and reimport with identical IDs and edge direction. |
| `wt-world-model` | `feat/world-model` | Record state, predicted effects and observations | Replaying a fixed trace offline reproduces the decision and its failed prediction. |
| `wt-learning` | `feat/learning` | Extract one reusable operation from approved examples | A held-out case passes and a counterexample narrows the claim. |
| `wt-reasoning` | `feat/reasoning` | Compose two compatible skills | A new goal is reached within budget and an incompatible pair is rejected. |
| `wt-causality` | `research/causality` | Compare one intervention with an unchanged baseline | The report names the controlled variables, failures and limits of the result. |
| `wt-agents` | `feat/agents` | Give a worker one scoped action | The allowed action succeeds and an out-of-scope write never occurs. |
| `wt-network` | `feat/network` | Exchange versioned records among three local peers | Reconnecting after a partition retains a conflicting report without duplicating a record. |
| `wt-privacy` | `feat/privacy` | Bind outgoing data to explicit consent | A changed packet requires fresh approval and a private test marker never leaves the machine. |
| `wt-verification` | `feat/verification` | Recheck a claim on an independent fixture | A failed local replay remains visible despite repeated positive reports. |
| `wt-benchmarks` | `research/benchmarks` | Freeze a held-out comparison | The report includes failed tasks, model calls and total costs for each arm. |
| `wt-desktop` | `feat/desktop` | Display evidence for one local decision | A user can inspect the source and decline sharing while offline. |
| `wt-papers` | `docs/research-papers` | Document an experiment for independent replication | The write-up names the exact fixture, command, result and limitation, and a second reader reproduces it. |

## Working independently

Open the directory of the chosen workstream in your editor. Commit only the intended changes there. Review the diff against `main` and propose a merge through the project’s contribution process. Use synthetic fixtures and keep private data outside every checkout. A worktree provides convenient file separation. It shares Git configuration and credentials with the other checkouts and provides no security isolation.

To test the helper against disposable repositories, run the following command in the main checkout.

```sh
python -B -m unittest discover -s tests/integration -p test_worktrees.py -v
```
