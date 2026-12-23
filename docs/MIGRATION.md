# Migrating the repository to graph-driven orchestration

[Overview](../README.md) · [Engineering plan](ORCHESTRATION_PLAN.md) · [Agent entry](../CLAUDE.md) · [Research companion](CLAUDE_ROADMAP.md) · [Source inventory](architecture/SOURCE_MAP.md)

**Successor recorded below:** [23 December 2026, transition to design 3.0](#23-december-2026-transition-to-design-30). The text above is the orchestration migration and stays as written.

This integration extends commit `8c74ecec9da8b3dadc2c8cf86e6612578238fe33`. It changes the active engineering question. Given the owner's goal, what evidence is missing, which locally available worker can supply it, and what observation should change the next decision? The original question about reducing repeated effort remains an empirical test of this design.

## How to resolve conflicting text

1. Follow the owner's current instructions and the project's privacy, security and governance rules. A document cannot grant a capability.
2. Read [CLAUDE.md](../CLAUDE.md) and the [engineering plan](ORCHESTRATION_PLAN.md) for the active implementation order. Use the [component contracts](architecture/README.md) for ownership and boundary details.
3. Check the actual code, tests and reproducible traces for current behavior. A proposed interface is never evidence of implementation.
4. Use the [research companion](CLAUDE_ROADMAP.md) for the skill-transfer study, issue references and evaluation controls. The active calendar is in the [roadmap](../ROADMAP.md). Keep the [strategy](STRATEGY.md) as a proposal and the [source review](INTEGRATION_REVIEW.md) as the interchange analysis. Do not convert research ideas into required production services.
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

## 23 December 2026: transition to design 3.0

Base: `9405084`. The work happened on a separate local review branch. Nothing was pushed, merged, published, trained or downloaded. The [design 3.0 page](V3.md) is now the canonical planning target. It supersedes the Seed Brain 2.0 direction for planning and keeps every M and E milestone, evaluation step and issue link as a durable identifier.

### Decisions

| Topic | Decision |
|---|---|
| ERGT | Owner decision, option A. ERGT stays private and outside this repository. The repository holds the [ReaderPort contract](specifications/reader-port.md) and an adapter that finds a local install through `NOVOX_ERGT_HOME`. A missing reader gives a precise status. A fixture reader is never labelled as V3 real. |
| Reader scope | Existing private readers read A3 and NT3 kinship text only. For code tasks the real reader is reported as unavailable. |
| M0 planner and dispatcher | Retained unchanged. The V3 service calls `decide()` and `dispatch()`. The fixed planner remains the comparator. |
| M1 journal | Retained as the record of execution attempts. A separate world journal sidecar holds V3 records. Import is read-only on the M1 file and checkpointed. |
| M2 projection, M3 preview | Retained unchanged. The V3 rehearsal adds the receipt case beside the M3 fixture. |
| Editor | Command IDs, the untrusted-workspace gate, confirmation and the reminder store are unchanged. The editor worker gained one operation, `v3`, that forwards to the CLI service. |
| Exchange (M5 seam) | A data-only recipient with quarantine, local review and withdrawal floors. Signatures and transport remain proposed. M5 still needs its recipient audit. |
| Evaluation | Step 1 is unchanged. Step 2 is the [mixed replay](../research/experiments/skill-transfer/lab/MIXED_REPLAY.md) from PR #29, merged unchanged on the review branch. The design 3.0 study is a separate, frozen [protocol](../research/benchmarks/v3-transfer-v1/protocol.md) with zero audited records. |
| B13–B20 | Deferred with a trigger, 23 December 2026. Every branch, tag, paper and earlier archive was searched; none gives their titles, so no meaning is assigned. Reopen when a source names them ([T29](TASKS.md)). |

### Integrating parallel branches into design 3.0

Every local and remote-tracking branch at the base is an ancestor of `9405084`. The parallel contribution in PR #29 (two commits on `research/mixed-replay-step2`, also based on `9405084`) was fetched read-only into a separate review ref, reviewed and merged with `--no-ff` on a new review branch. Its commits, authorship and wording are unchanged. The only conflict was the status page, resolved by keeping its work queue verbatim and adding the design 3.0 audit as one blocked row. For any later parallel branch:

1. Leave the branch untouched. Compare it with `git merge-base`, `git log --left-right --cherry-pick` and `git diff --name-status` against the current base.
2. Map each change to a row of the module table in [design 3.0](V3.md). Reuse an existing implementation when tests agree. Record one canonical implementation when two exist.
3. Keep provider labels. A reader that is not a verified local ERGT install must say `fixture` or `unavailable`.
4. Write new V3 records through `world.py`, never into the M1 journal or the editor reminder store. Keep ERGT and any CC-BY-NC material out of the tree.
5. Integrate on a new review branch, preserve authorship and run `python -B scripts/check.py` plus the Node editor tests.

### Rollback

The base branch is untouched. The migration adds modules and tests and edits documentation. The world journal is a new file that nothing reads by default. To return to the previous behaviour, keep using `main` or revert the migration commits on a review branch. The rehearsal showed that the M1 file stays byte-identical through an import and that the old client still audits it. A V3-native record has no legacy representation and is reported as preserved, not lost.

## 24 December 2026: the full design enters the repository

Until this date the repository tracked what was built from design 3.0 but did not contain the design. [DESIGN_3.md](DESIGN_3.md) is now its public edition. [V3.md](V3.md) remains the page that tracks the built state. Where earlier text calls V3.md "the design 3.0 page" or the canonical target, read the two together: the design for direction, V3.md for state. This is a documentation change. No code, test, protocol, result or data changed, and nothing was published.

### What changed

| Document | Disposition |
|---|---|
| [DESIGN_3.md](DESIGN_3.md) | New. Seventeen sections with the numbers of the source design. Each part is labelled Implemented, Proposed or Unresolved against the code. |
| [V3.md](V3.md) | Now states its relation to the design, names the AST baseline and says that the service does not yet call the learning module. License detail about private material was shortened. |
| [Architecture](architecture/README.md) | Rewritten around the data flow from observation to exchange, with the current flow beside the target. B01 to B12 keep their IDs, titles and contract links and gain a design 3.0 role. The earlier single decision loop diagram is replaced by these two flows. |
| [Engineering plan](ORCHESTRATION_PLAN.md), [worktrees](worktrees.md) | Milestones and lanes mapped to the design. The outdated instruction to begin with M1 now names M4. |
| [Shared skills blueprint](blueprints/shared-skills.md) | A note separates its pilot weeks and thresholds from the design's 90 days and margins. |
| [Exchange boundary](specifications/README.md) | Now says that part of the claim format is already implemented locally. |
| Component contracts | Twenty-one of the 39 guides gained a short note because they were silent about a design 3.0 responsibility or its state. The [local decision loop guide](../core/orchestration/README.md) now links the design and says which modules the service does not call. |

### What was left out of the public edition

ERGT is private by owner decision. The source design cites private experiments, records and a manuscript, mainly in sections 2, 9, 10, 12 and 17. Their numbers, results and file names are omitted. The public edition keeps the design rule each one led to and says that the evidence cannot be reproduced from this repository. Proposed budgets, sample sizes and advancement margins are kept, because they are plans and not results.

### What was deliberately left unchanged

- The dated sections above, including the original orchestration migration and the decisions of 23 December.
- Frozen protocols, benchmark files, results, fixtures and the research papers.
- [SOURCE_MAP.md](architecture/SOURCE_MAP.md), [VSCODE_REUSE.md](architecture/VSCODE_REUSE.md) and their pin files. They are dated source reviews and do not conflict with the design.
- The results, pilot thresholds and pilot calendar of the shared skills blueprint.
- Component guides whose contract already matches the design, and the optional goapauto bridge. The [extension guide](../applications/vscode/README.md) is also packaged into the VSIX and already describes the rehearsal.
- B13 to B20. They stay deferred until a source names them ([T29](TASKS.md)).

To undo this change, revert its commit. No stored data depends on it.
