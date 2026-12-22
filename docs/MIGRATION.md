# Migrating the repository to graph-driven orchestration

[Overview](../README.md) · [Engineering plan](ORCHESTRATION_PLAN.md) · [Agent entry](../CLAUDE.md) · [Research companion](CLAUDE_ROADMAP.md) · [Source inventory](architecture/SOURCE_MAP.md)

This integration extends commit `8c74ecec9da8b3dadc2c8cf86e6612578238fe33`. It changes the active engineering question. Given the owner's goal, what evidence is missing, which locally available worker can supply it, and what observation should change the next decision? The original question about reducing repeated effort remains an empirical test of this design.

## How to resolve conflicting text

1. Follow the owner's current instructions and the project's privacy, security and governance rules. A document cannot grant a capability.
2. Read [CLAUDE.md](../CLAUDE.md) and the [engineering plan](ORCHESTRATION_PLAN.md) for the active implementation order. Use the [component contracts](architecture/README.md) for ownership and boundary details.
3. Check the actual code, tests and reproducible traces for current behavior. A proposed interface is never evidence of implementation.
4. Use the [research companion](CLAUDE_ROADMAP.md) for the 90-day study, issue references and evaluation controls. Keep the [strategy](STRATEGY.md) as a proposal and the [source review](INTEGRATION_REVIEW.md) as the interchange analysis. Do not convert research ideas into required production services.
5. Consult the original position paper as a dated public argument. Record a correction or a new edition separately. Published material, historical findings and repository history must remain reproducible.

## What changed and what remains open

| Area | Previous emphasis | Active interpretation and remaining work |
|---|---|---|
| [README](../README.md), [vision](../VISION.md), [manifesto](../MANIFESTO.md) | Reuse the value of a paid question | Expose a working choice of the next action and retain the public commitment to freedom, access and ownership. An opt-in claim can help another operator. |
| [Research](../RESEARCH.md), [roadmap](../ROADMAP.md), [technical paper](../research/papers/architecture.md) | Transfer and fewer model calls | Test separately whether history helps, links help and total costs fall. Preserve the original capability ladder and trial thresholds. |
| [Core](../core/orchestration/README.md) and [agents](../agents/orchestrator/README.md) | A world model and an orchestrator described at a high level | M0 derives a route on invented positive facts and dispatches one trusted worker. M1–M4 add durable evidence, explanations, coding preview and a measured policy. |
| [Worktrees](worktrees.md), [architecture](architecture/README.md) and 39 existing component guides | Parallel work by subsystem | Each area now contributes to the same decision through world evidence, capabilities or the temporary plan. Keep the twelve existing branches and avoid mass merges. |
| [Exchange](specifications/README.md), [privacy](../PRIVACY.md), [security](../SECURITY.md), [governance](../GOVERNANCE.md) and [decisions](decisions/README.md) | Transfer tested solutions and protect local data | Preserve the existing file experiment. Future peers exchange reviewed evidence and objections. A local grant, binding, task or executable never travels with a claim. |
| [Shared skill design](blueprints/shared-skills.md), [benchmarks](../research/benchmarks/README.md) and [datasets](../research/datasets/README.md) | Evaluate a shared library | Add flexible flat and fixed controls, compare updates on and off, count planning cost and test fresh families. |
| [Contributing](../CONTRIBUTING.md), the tested-solution issue form and [translations](translations/README.md) | Supply a working example | Describe the expected outcome and which decision should change. A counterexample without a working solver remains valuable. |
| [Interoperability](../scripts/interop/README.md) and [source map](architecture/SOURCE_MAP.md) | Interchange probes | Add a separately reviewed optional planner comparison and a subgoal probe. Leave the default runtime dependency-free beyond Python. |

## Relating the nine research steps to the engineering plan

| Companion steps | Engineering gate | Single source of behavior |
|---|---|---|
| 1 and 2, protocol and baselines | Prepare alongside M1. Freeze before M4 evaluation. | Keep mixed workloads in the research lab. Do not train on sealed families. |
| 3, durable records | M1–M2, then M5 for the exchange projection | The private journal owns execution attempts and budgets. The record interface projects versioned claims and edges. Implement the importable interface in `core/orchestration/records.py`, document it under `core/graph-kernel/` and never create a second execution ledger. |
| 4, prediction and observed transition | M2–M3 | Domain examples live with the world-model trial. The reusable code consumes the same projection and journal. Keep the recipe translator optional. |
| 5 and 6, paired comparisons and revision | M4 | Learning proposes a scoped rule. The policy consumes that rule. Use one update implementation for both the lab and CLI. |
| 7, routing | M4 development, M6 held-out comparison | Use the same planner and dispatcher, exposing trace fields to the evaluator without exposing hidden labels to the worker. |
| 8, two owners and three stores | M5 | Activate only after an approved exchange contract and synthetic privacy tests. |
| 9, analysis | M6–M7 | Keep the study report separate from the decision to change a default. |

## Preserve these boundaries

- The [original position paper](../research/papers/global-brain.md), corresponding [PDF](../research/papers/global-brain-preprint.pdf), figures, citation metadata and [MIT license](../LICENSE) retain their original bytes. No article, issue, remote branch or public release is changed by a local package.
- Retain the original [world-model trial](../core/world-model/trial.py), [text experiment](../research/experiments/skill-transfer/README.md), pinned fixtures, lab scripts, audit, frozen reports and old tests. Existing readers continue to interpret their own records. A toy action unit and a historical search operation cannot be added or equated.
- M0 adds Python modules, tests, examples and documentation. It performs **no database migration**, model download, background collection, registry operation or conversion of user records. The in-memory catalogue history expires at process exit.
- If a future reader needs legacy data, define an opt-in read-only importer. Validate the source version, map legacy facts to untrusted scoped claims, keep original IDs as provenance, report losses and quarantine ambiguity. Write to a separate versioned store. Compare counts, objections and replay results before switching. Leave the source restorable. Unknown versions must fail closed.
- Existing worktrees may still carry their previous assumptions. Check the branch base and local edits first. Integrate on a new branch, check [the worktree plan](worktrees.md) and bring each active stream forward individually. Preserve unrelated edits and local history.

## Acceptance and rollback

Run M0 in the [engineering plan](ORCHESTRATION_PLAN.md). Verify that the new reader changes the last route, the old controls remain reproducible, and no old fixture or executable has changed. Check the diff of every edited document and the optional source boundaries. If the receiving branch has moved, inspect overlapping work before replaying the integration commit. Preserve newer changes and rerun both studies.

Before merging, a reviewer may simply keep the base branch and leave the isolated review branch aside. After merging, revert the isolated integration commit on a review branch with `git revert` using the SHA actually applied. If it was a merge or squash, inspect its parents and integrated diff first. Never hard-reset another contributor's checkout. M0 has no persistent data to unwind. Future store upgrades require their own restore test before adoption.
