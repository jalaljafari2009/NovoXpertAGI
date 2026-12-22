# NovoXpertAGI · Source review and integration plan

**Engineering decision proposal · 21 December 2026 · For maintainers and contributors**

[Skill transfer study](CLAUDE_ROADMAP.md) · [Orchestration plan](ORCHESTRATION_PLAN.md) · [Paired audit](../research/experiments/skill-transfer/skill-effect-audit/README.md) · [Optional format checks](../scripts/interop/README.md)

**Keep the core independently authored and usable under MIT.** Import selected SkillClaw files as data. Offer an optional, offline GEP format adapter. Implement a paper-based XferAgent comparison independently. Keep publication, trust, state prediction, skill selection and execution authority inside Novo. No external engine is needed to open, run, export or fork a personal graph.

This review preserves the evidence from pinned public source, published packages and a paper. For the 22 December 2026 planning and execution review, consult the [source map](architecture/SOURCE_MAP.md). A skill received from another owner remains a claim. Only the receiving node can associate it with a reviewed local implementation and admit it to the capability graph. The accompanying experiment measures the effect of making a skill available to a bounded search. It measures neither production inference savings nor competitive superiority.

## 1. What was inspected

| Snapshot | Evidence and decision |
|---|---|
| [NovoXpertAGI · d3a8e67](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/README.md) | The public snapshot has an [MIT notice](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/LICENSE) for NovoXpertAGI contributors. Its [text experiment](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/research/experiments/skill-transfer/LICENSE) retains a separate MIT notice for Open Skill Graph contributors. Preserve both. The [blueprint](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/docs/blueprints/shared-skills.md) describes the goal. Treat the runnable lab and [world-model trial](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/core/world-model/trial.py) as the starting code. |
| [SkillClaw 0.4.0 · 334ddf8](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/pyproject.toml) | [MIT](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/LICENSE) permits adaptation and redistribution subject to the notice requirement. Keep the complete original notice with any copied or adapted substantial portion. Code supplied by SkillClaw users has separate rights. |
| [Evolver 1.94.0 · db8a477](https://github.com/EvoMap/evolver/blob/db8a47701a831edc97b70e1541dd6d2b79609dae/package.json#L1-L23) | The manifest declares GPL-3.0-or-later and the [repository license](https://github.com/EvoMap/evolver/blob/db8a47701a831edc97b70e1541dd6d2b79609dae/LICENSE) contains GPLv3. No source import, translation of implementation or runtime linkage into the MIT-only core. |
| [Evolver 2.0.65 · d8cd3b0](https://github.com/EvoMap/evolver/blob/d8cd3b003a5cef5a56e9d6d2ef437c6156fa3b1e/README.md#L303-L305) | The release README states GPL-3.0-or-later. The [root manifest](https://github.com/EvoMap/evolver/blob/d8cd3b003a5cef5a56e9d6d2ef437c6156fa3b1e/package.json) and seven direct EvoMap package manifests inspected lack a license field. No standalone license text was found in those npm archives. Treat the README as a GPL signal and obtain clarification on package coverage before considering redistribution. No permissive grant was verified. |
| [GEP SDK 1.15.0 · dc16d00](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/package.json) | The npm artifact matches the published git head for all 21 files. [NOTICE](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/NOTICE) places code and schemas under [Apache-2.0](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/LICENSE) and the specification text and documentation under CC BY 4.0. [Versions 1.0–1.2 were GPL](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/README.md#L120-L145). Use an exact optional dependency with a lockfile. |
| [XferAgent · arXiv:2610.19581v1](https://arxiv.org/abs/2610.19581v1) | Checked the article, code pointers and public GitHub repository searches by name and paper ID. No attributable code release with a verified software license was located. The [article distribution grant](https://arxiv.org/licenses/nonexclusive-distrib/1.0/license.html) is for arXiv. Treat this as a paper only. |

The SDK default branch [8ac1d36](https://github.com/EvoMap/gep-sdk-js/blob/8ac1d368aa0b6f6ba6dd4b43f8ff10e6ee2cf343/package.json) also says 1.15.0 but differs from the published package in the task schema, constants and entrypoint files. For reproducibility, the recommended identity is the npm artifact with integrity `sha512-nRddeP0Fup/vIrTlaq4ROOO1sIcF+jwlO9FBK9ymsih3ACluqnuD7jHaPuRJgR6GC5ZjuG/l3B3aWFzPjdFiKw==`. Read the release [manifest](https://registry.npmjs.org/@evomap%2fgep-sdk/1.15.0) before upgrading.

## 2. Reuse at the boundary

### SkillClaw

| Source inspection | Integration choice |
|---|---|
| [Bundle helpers](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/skillclaw/skill_bundle.py#L29-L159) | In a separate optional adapter, use `normalize_bundle_rel_path`, `bundle_file_records`, `bundle_tree_sha256` and `bundle_entrypoint_text` on an owner-selected, bounded mapping. These functions rely on the standard library. A minimal independent reader for one selected UTF-8 file is enough if no bundle compatibility is needed. |
| [Parser](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/skillclaw/skill_manager.py#L75-L150) and [ranking](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/skillclaw/skill_manager.py#L456-L527) | Treat the name as a display label. The upstream short name hash cannot identify versions. Use a new content ID, retain the upstream ID privately, and keep extra metadata and file paths private. Benchmark similarity plus historical feedback as a baseline. |
| [Mirror semantics](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/skillclaw/skill_hub.py#L552-L569) and [config](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/skillclaw/config.py#L95-L143) | Do not mirror into personal storage. A full pull may remove local-only skills. Sharing defaults off in the configuration class, but existing sharing configurations can default to uploading sessions. Import from a staging directory with no proxy, uploader or cloud credentials. |
| [Replay worker](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/skillclaw/validation_worker.py#L142-L234) and [job builder](https://github.com/AMAP-ML/SkillClaw/blob/334ddf82856826b7a259470c6670fb0ef5ce2dc4/evolve_server/engines/workflow.py#L502-L518) | The replay branch compares a candidate and baseline on up to three cases using model responses and a scorer. It sets `safe_to_publish` to the candidate mean. Retain an optional model opinion as a claim. Separate local correctness, personal disclosure consent and redistribution rights. Never forward the job payload. |

For version one, reject symlinks, duplicate normalized paths, excess size and unexpected attachments. Do not point a recursive reader at a private project. Treat Markdown as inert input, including any embedded instructions. Files filtered out of a bundle change its identity. Require an owner-reviewed source and rights record before sharing a derivative. Thirteen Python files carry MetaClaw adaptation markers, including the manager and proxy. The bundle helper lacks this marker. Review upstream provenance before widening the import. No full dependency clearance was performed.

### EvoMap

Use an optional `adapters/gep/` package. The core reads Novo's own records through a data interface and can run without Node.js, a Hub account or any network access. [SDK exports](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/src/index.js) cover format helpers. They do not provide the engine's selection policy.

| External data | Local interpretation | Never infer |
|---|---|---|
| [Gene](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/schemas/gene.schema.json#L103-L145) | Candidate strategy, stated scope and proposed verifier profile. Bind operations locally by reviewed identifier. | Execution permission from a validation command. |
| [Capsule](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/schemas/capsule.schema.json#L143-L242) | A sender's report. Keep source bytes private. Discard prompts, diffs, traces, paths, session IDs and free-form metadata from public projections. | A correct result from a sender's confidence score. |
| [EvolutionEvent](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/schemas/evolution-event.schema.json) | External lineage or claim about a transition. Link the source ID without overwriting local history. | A locally observed cause from an event timestamp. |
| [Recipe](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/schemas/recipe.schema.json) | Ordered proposal. Require local type, effects and permission checks for every step before allowing the first one. | Permissions inherited from a parent recipe. |

Use the pinned JSON Schema, [ID helpers](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/src/contentHash.js#L22-L61) and [evidence classifier](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/src/capsuleEvidence.js#L23-L89) separately. Restrict accepted versions and record types. A missing mode can classify as legacy even when required fields are absent. A conforming reference-only document can include a positive outcome and no execution. Keep both outside trusted execution. Preserve the original external ID and issue a new local ID for a projection. Put provenance, license scope, consent and receiver receipts in a separate envelope. Gene, Capsule and EvolutionEvent reject extra top-level fields. The [Recipe create payload](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/schemas/recipe.schema.json) accepts them. Use the same external envelope for all four by local policy.

Check `verifyAssetId` for Gene, Capsule and EvolutionEvent. Apply `classifyCapsuleEvidence` only to Capsule. A Recipe create payload requires a title and steps and has no required top-level asset ID or schema version. A server can assign an ID later. Validate the payload against the pinned Recipe schema and resolve every referenced Gene or Capsule independently from reviewed local data. Reject unresolved steps for execution. A separate [Recipe probe](../scripts/interop/check_imports.py) exercises the shape of this payload.

The [GEP specification](https://github.com/EvoMap/gep-sdk-js/blob/dc16d000426088f473770f78db181c02c5a74f19/spec/gep-spec-v1.md#L248-L269) already describes hypotheses, predictions and a history of attempts. These names alone do not distinguish Novo. V1 [validator code](https://github.com/EvoMap/evolver/blob/db8a47701a831edc97b70e1541dd6d2b79609dae/src/gep/validator/index.js#L57-L143) handles commands from the Hub. Novo should resolve a verifier name to an independently installed local implementation. V2 [publication policy](https://github.com/EvoMap/evolver/blob/d8cd3b003a5cef5a56e9d6d2ef437c6156fa3b1e/packages/evolver-core/dist/assetstore/publishPolicy.js#L5-L25) defaults to automatic mode when the policy file is absent. The separate [Hub terms, section 6](https://evomap.ai/terms) grant broad usage rights on publication. Keep publishing disconnected by default.

The [V2 manifest](https://github.com/EvoMap/evolver/blob/d8cd3b003a5cef5a56e9d6d2ef437c6156fa3b1e/public.manifest.json) lists obfuscated sections. In V1, 44 of 86 JavaScript files under `src/gep` had at most three line breaks and contained obfuscation-style identifiers. This is a source-readability observation. The engine was not executed and its hidden behavior has not been certified.

### XferAgent

Use [sections 3.2–3.5](https://arxiv.org/abs/2610.19581) to design a separate reference policy. Write original code and original fixtures. Cite the paper, and mark deviations. Do not include paper text, tables, prompts or an unlicensed implementation.

1. Keep rich private cases locally. Export selected generalizations with separate provenance for each contributor. Keep ambiguous near-matches distinct.
2. Select task-related anchors. Use personalized PageRank on a bounded graph and keep retrieval costs in the budget.
3. Build a temporary joint view, prefer local detail, and exclude the receiver's own observations from the shared prior. Never collapse contradictions during ranking.
4. Compare the paper's task-reward update for each experience placed in context with a measured marginal-effect policy. Use paired checks on training cases, then freeze the selector for evaluation.

The paper's evaluation concerns text experiences for LLM agents. Its limitations describe residual privacy uncertainty. A local policy inspired by the paper must be labeled as such until independently validated against the authors' setup.

## 3. What Novo should build

This table maps the responsibilities of the original [twelve blocks](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/docs/architecture/README.md). Reuse the public project's MIT code where appropriate, retaining its notices. Keep vendor imports outside the core.

| Existing or proposed implementation | Contract and first acceptance test |
|---|---|
| `core/orchestration/records.py` and `protocols/evidence/` | Persist immutable revisions of claims, skills, predictions, observations and objections. Replaying the same record through two mirrors adds no evidence. Two contradictory observations survive round trips. |
| `core/world-model/transitions.py` | Given local state, goal and constraints, predict a change and a falsifier before choosing a worker. Save observed effects separately. Extend [trial.py](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/core/world-model/trial.py#L40-L103) with pre-execution predictions. The existing evaluator already distinguishes retries, reused keys and unstable keys. Keep `logical_id` hidden from the planner. Defer when stability or uniqueness is unknown. |
| `core/skill-synthesis/recipes.py` and `agents/tools/` | Turn repeated successful traces into versioned, typed operations with preconditions, exclusions, effects, cost and local verifier IDs. Use the existing [mine and search lab](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/research/experiments/skill-transfer/lab/skills.py) as a test fixture. A new operation needs a local binding. Unknown steps reject the complete recipe before execution. |
| `core/causality/paired_replay.py` | Compare the same task with and without one candidate at a fixed budget. Separate gains, losses, false accepts, abstentions and total work. An untested claim remains available for inquiry. A worker's report alone cannot promote it. |
| `core/learning/scope.py` and `core/orchestration/policy.py` | Condition decisions on observable state, version, verifier and resource limit. Reserve task-family labels for analysis. On conflicting evidence, propose a narrower scope and evaluate on new cases. Defer or request a missing fact when uncertain. The original claim and objections remain available. |
| [Local planning](../core/orchestration/README.md) and [dispatch](../agents/orchestrator/dispatch.py) | The catalogue prototype derives a plan from declared effects and unmet requirements. Extend the planner to compare a local recipe, a short probe, a tool, an authorized model and a human question. Each plan should identify dependencies, limits and stop criteria. A worker receives one scoped job. If the independent check fails, cancel dependent actions and replan. No preference score grants authority. |
| `privacy/consent/release.py` and `network/replication/receipts.py` | Separate consent to call a model, disclose data, publish a derivative and run a tool. Bind release approval to the exact reviewed bytes, destination, rights and purpose. Keep two independent stores usable offline. Import as untrusted records. Re-test on the receiver's own cases. Withdrawal marks future use and cannot promise deletion of existing public copies. |

### End-to-end acceptance scenario

Node A fixes a duplicate event by assigning a key per intent. It records the prediction and a synthetic replay, then shares an approved recipe and test. Node B tests a different project where two intents can share a key. Its local verifier flags the lost event and stops the next agent. B sends only an approved objection. A retains both observations, learns the stricter rule and asks for a reliable intent identifier when the precondition is unknown. On a third, unseen repository the planner must choose correctly without a provider-specific service. Count any model use in extraction, planning, grading or adaptation separately.

A favorable outcome requires both a receiver benefit and a usable private branch when the shared service is offline. Start with files and two separate databases. Replace transport only after the two-way consent and replay tests work.

## 4. New evidence from Novo's own code

We held the original task lists and grading inputs fixed. We removed one of six macro edges at a time, leaving all primitive operations available. Each pair ran under the same operation cap. The input definitions and [original scores](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/research/experiments/skill-transfer/lab/strategy_results/summary.json) come from the public commit. We checked 860 original task-budget rows, including operation counts, before using the comparisons.

**Example macro** · `normalize → casefold → strip_edges`. This macro is absent from the personal-only library.

| Synthetic suite | Cap | Solves with all six | Solves without this macro | Gains from availability | Losses from availability | Hidden failures with / without |
|---|---:|---:|---:|---:|---:|---:|
| Original, 66 tasks | 600 | 24 | 22 | 5 | 3 | 4 / 4 |
| Wrapped, 364 tasks | 600 | 42 | 42 | 2 | 2 | 21 / 15 |
| Original, 66 tasks | 1,500 | 32 | 28 | 4 | 0 | 7 / 7 |
| Wrapped, 364 tasks | 1,500 | 105 | 111 | 11 | 17 | 30 / 22 |

At 600 operations on the wrapped set, the ratio of wrong answers among all returned answers was 21/63 (33.3%) with this macro and 15/57 (26.3%) without it. The latter setting abstained six more times. Even with equal solve counts, the full library gained tasks 23 and 287 while losing 66 and 298. At 1,500 operations the sign of the net effect differs between the two suites. A global score hides these tradeoffs.

The result is conditional on this search order, the five other macros and the budget. It measures availability, including competition for search work. Removing one macro can change a result even when the returned path does not use it. Do not sum marginal effects or interpret these figures as rollout evidence. These synthetic workloads are already public and contain planted patterns. No LLM ran. The comparison cannot establish reduced inference, the effectiveness of any competitor, or general intelligence.

### Decision rule for a future independent study

1. Compare the existing model-assisted workflow, a personal graph, a personal graph with shared experience, a fixed retrieval policy, and the proposed task-specific policy. Label independent approximations accurately. Do not present an approximation as a head-to-head vendor result.
2. Split by repository family. Fit only on training data, freeze the selector before evaluation, and compare at 0, 100 and 500 relevant verified experiences. Account for discovery, ranking, replay, network, human review and inference, including failed attempts. Test disconnected operation separately.
3. Use the existing [proposed pilot criteria](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/research/benchmarks/README.md) at 500 experiences. Relative to personal, target at least 10 percentage points more independently solved assignments and 10 points fewer assignments using any model, at most 2 points lost in overall correctness, and at most 10% higher total cost per correct result. Report paired uncertainty, coverage and false accepts. Stop on unauthorized disclosure. Beating personal alone cannot establish superiority over another product.

## 5. Rights, distribution and control

- **Keep the core portable.** A clean checkout must build and run the core without vendor SDKs, credentials, network or compulsory accounts. In CI, remove the adapters and run the acceptance scenario again. Restrict external dependencies to optional packages and keep a component inventory with source, commit, license, notices, modifications and review dates.
- **Record rights per layer.** Separate the license for software, each contributed skill, its test data, a model's output and its associated service terms. No grant to republish follows from paying for tokens. Unknown rights keep an item out of shared export. Preserve the license and notices for material you are authorized to use.
- **Preserve upstream terms.** A distributed derivative of GPL code may have to be licensed as a whole under GPL. An independent implementation can coexist with a separate program. A process boundary alone does not settle whether a combination is a derivative. Keep the core independent and exchange documented data only. If redistributing Apache components, include the license, relevant notices and NOTICE attribution, and flag modified files. Credit adapted CC BY specification text and identify changes. Avoid upstream branding.
- **Define ownership before accepting outside code.** MIT permits others to reuse and fork code. It does not assign contributors' copyright to NovoXpert. Under the current [contribution instructions](https://github.com/jalaljafari2009/NovoXpertAGI/blob/d3a8e67383d665b22c8171b4f8d0fc6d06e2a90b/CONTRIBUTING.md#L21-L35), contributions should be distributable under MIT. Keep a provenance record and obtain a rights certification. A DCO sign-off certifies the right to contribute. It does not assign ownership. If exclusive company title to the original core is a business requirement, review employee and contractor agreements and obtain appropriate assignments from rightsholders before relying on that claim. Publishing under MIT still grants downstream rights.
- **Scope of this review.** These are engineering recommendations, not a legal opinion. Copyright in the US distinguishes a method from its expression. Write original code from the research description and cite the paper. No patent, trademark, jurisdiction-specific title, transitive license or model-provider clearance is implied.

[MIT terms](https://opensource.org/license/mit) · [GPLv3 §§5–6](https://opensource.org/license/gpl-3.0) · [Apache-2.0 §§4, 6](https://www.apache.org/licenses/LICENSE-2.0) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Developer Certificate of Origin](https://developercertificate.org/) · [US Copyright Office, software](https://www.copyright.gov/register/tx-programs.html) · [US copyright ownership and transfer, §§201 and 204](https://www.copyright.gov/title17/92chap2.html)

## 6. What actually ran

| Scope | Observed result |
|---|---|
| Public Novo snapshot before this review (d3a8e67) | 42 tests across seven suites passed. The checker also validated 329 local documentation links. |
| SkillClaw | 43 tests passed across the selected path safety, bundle support, mirror backup, session upload and evidence window files. No live provider, shared account or full deployment was tested. |
| GEP SDK | 130 tests passed at the published artifact's commit. 131 passed in the later default-branch snapshot. The package-only probes checked an incomplete legacy object and a valid reference-only object. |
| Paired macro audit | 430 tasks × 2 budgets × 6 omissions gave 5,160 paired comparisons. Two runs produced byte-identical result files. |
| Evolver and XferAgent | Evolver source and packaging inspection only. No author-provided XferAgent code was verified or executed. No head-to-head performance claim follows. |

Rebuild the [24 summary rows](../research/experiments/skill-transfer/skill-effect-audit/results/effects.csv) and [5,160 paired rows](../research/experiments/skill-transfer/skill-effect-audit/results/paired.csv) with the [audit script](../research/experiments/skill-transfer/skill-effect-audit/skill_effect_audit.py). The [input hashes](../research/experiments/skill-transfer/skill-effect-audit/results/inputs.json) pin the lab inputs. The [optional probes](../scripts/interop/check_imports.py) and [expected output](../scripts/interop/expected.txt) use separate reviewed checkouts. This change includes no third-party engine or SDK source.
