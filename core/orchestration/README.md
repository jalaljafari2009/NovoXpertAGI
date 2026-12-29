# A local decision loop

[Architecture](../../docs/architecture/README.md) · [Engineering plan](../../docs/ORCHESTRATION_PLAN.md) · [Demonstration](../../research/experiments/orchestration/README.md) · [Source decisions](../../docs/architecture/SOURCE_MAP.md)

**Implemented as a bounded research prototype.** A caller supplies a goal and a view of the world. Skills describe what they can change. The planner can discover a new route after a local owner adds a suitable implementation. The demonstration uses pure in-process functions on invented data.

## Design 3.0 rehearsal modules

Added on the migration branch beside M0–M3, which are unchanged. They follow the data flow of [design 3.0](../../docs/DESIGN_3.md). [V3.md](../../docs/V3.md) records their state. The service does not yet call the learning or exchange modules.

| Module | Role |
|---|---|
| [reader.py](reader.py) | ReaderPort adapter. `FixtureReader` for rehearsals, `ErgtReader` for a local install of the separate [ERGT engine](https://github.com/jalaljafari2009/ERGT) via `NOVOX_ERGT_HOME`. No fallback. `check_response` validates every answer, including the non-learned [AST baseline](../../adapters/readers/ast_baseline.py). |
| [world.py](world.py) | Versioned world journal sidecar, checkpointed shadow import of the M1 journal, withdrawal floors, optional [evidence roots](../../docs/specifications/evidence-and-flow.md#withdrawal-by-origin), rollback delta. |
| [index.py](index.py) | Lookup tables beside the world journal. They find the few records that decide about one request. They hold no state and no answer, and can be deleted at any time. [How it works and what it saves](../../research/benchmarks/world-index-1/README.md). |
| [service.py](service.py) | Check My Fix, Remember This and Continue Elsewhere over the M0 planner and dispatcher. |
| [learning.py](learning.py) | Diagnosis, local question drafts, an inert scripted teacher reply. |
| [exchange.py](exchange.py) | Data-only lesson exchange persisted in the world journal. |
| [profile.py](profile.py), [lesson.py](lesson.py) | Admission of one code reading and data-only lessons. In review. The reader bridge calls the admission, the service calls neither. See [evidence and flow](../../docs/specifications/evidence-and-flow.md). |
| [composition.py](composition.py) | Answer a relation question from supported records, or name the one missing rule. Stores a checked rule with the observation it cites. |
| [rehearsal.py](rehearsal.py) | Fixture-only shop and hand-authored readings. Never user data. |

```sh
python -B applications/cli/v3.py status
python -B applications/cli/v3.py check --execute --implementation none
```

## Call flow

| Interface | Responsibility |
|---|---|
| [Skill, View, Route, Decision](model.py) | Immutable sets of accepted facts, disputed facts, goal conditions, current grants, approved bindings, local exclusions, revision and budget. A skill declares needs, invariants, predicted effects, a capability, a verifier reference and positive action units. |
| [project](planning.py) | Index producers by effect. Walk backwards through the unmet conditions. A missing seed cannot be manufactured by a cycle. An absent fact is unknown. Disputes require a separate resolution. |
| [decide and validate](planning.py) | Run bounded uniform-cost search over positive effects by default. Validate the proposed identifiers, permissions, conditions, contribution to the goal and cost. Rebuild a dependency graph even for an external proposal. Report typed gaps if blocked. |
| [dispatch](../../agents/orchestrator/dispatch.py) | Recheck the view and all required bindings, call the first worker and its checker, and return a receipt. No later step is implicitly authorized. A changed snapshot invalidates the receipt. |
| [LocalHistory](evidence.py) | A deduplicated, in-memory set of exclusions by skill, scope and verifier. In this experiment a rejected formatting result narrows the next choice. Exceptions and permission failures do not count as contrary evidence. |
| [project_view, resolve and explain](projection.py) | Resolve one owner's observations into a `View`. Only locally checked observations become facts. Predictions, imported endorsements, unchecked and superseded reports stay inspectable but satisfy nothing. Support plus opposition is a dispute. Index producers and dependents per fact. The explanation lists the goal, gaps, candidates, each selected step with the evidence or step behind every need, its charge, and one reason for every other skill. |
| [Journal and JournalHistory](journal.py) | A private, versioned SQLite file of dispatch receipts per owner. It debits action units once, derives scoped objections from accepted rejections and can rebuild them by replay. It stores no grant, binding, callable, raw input or model output. |
| [preview](../../research/experiments/orchestration/catalogue.py) | Stage observations, replan, and finish only on a checked goal. No raw input or private project is read. |

```sh
python -B scripts/orchestration_demo.py --trace
python -B -m unittest discover -s tests/unit -p test_planning.py -v
python -B -m unittest discover -s tests/integration -p test_dispatch.py -v
```

The planner and dispatcher consume **trusted local Python objects**. A solver proposes IDs only. The planner never executes an action. No supplied string is evaluated as code. Core modules import no vendor packages. The [optional comparator](../../adapters/goapauto_bridge/README.md) stays outside this path.

## Replay a decision after a restart (M1)

```sh
python -B scripts/orchestration_demo.py --replay-demo
python -B -m unittest discover -s tests/integration -p test_journal.py -v
```

The demonstration creates a journal in a temporary directory, runs `007` in one process and lets that process exit. A second process reopens the file and runs three invented tasks. The result must equal an uninterrupted in-memory history.

| Task after the restart | Units | Why |
|---|---:|---|
| `042` identifier, same owner | 4 | The scoped objection to `compact` was replayed |
| `042` quantity, same owner | 3 | The objection covers identifiers with a leading zero only |
| `042` identifier, another owner | 6 | Owners never share a journal history |

Tests also cover a brand-new store and a revised verifier (6 units each), all ten reference cases for both planners, exact retries, conflicting reuse of an attempt ID, stale and parallel writers, a failure before commit, a process killed inside a transaction, unknown versions and foreign files.

**Schema `novoxpert.journal.v1`.** Four tables. `meta` names the schema. `heads` holds a monotonic revision and the units spent per owner. `events` holds one canonical JSON record per `(owner_scope, task_id, attempt_id)` with a unique revision, the expected revision, an accepted flag and a SHA-256 digest. `objections` is a projection of accepted rejections keyed by owner, skill, scope and verifier. A record contains exactly `v`, `skill`, `contract`, `worker`, `verifier`, `status`, `charged`, `scope` and `against`. The contract is a digest of the skill declaration, not of its code.

**Rules.** An exact retry returns the recorded result without a second debit. A reused ID with different content fails closed. A writer whose expected revision is stale is still charged, because the work happened, but its record is not evidence. Only a scoped `rejected` receipt can object to a skill. Errors, timeouts, revocations and missing checkers cannot. An unknown schema or record version, or a foreign file, is refused. There is no migration, upgrade or downgrade path yet. `audit` compares the projection and the debit with a full replay.

**Limits.** One local file and one host. There is no encryption at rest, compaction, deletion or export. The per-owner budget is a running sum, not a ceiling. Scopes are the experiment's handwritten strings. A single rejection excludes a formatter for that owner, scope and verifier revision until a later policy can weigh support against objections (M4).

## Explain a route from observations (M2)

```sh
python -B -m unittest discover -s tests/unit -p test_projection.py -v
```

Registering a dictionary reader is a data change only. It turns a blocked task into `read_dictionary -> compact -> check`. The explanation records `preserve: higher_cost` and `read_schema: unreachable:schema`. Removing the reader restores the original decision. A disputed prerequisite, an imported endorsement or a revoked grant stops with a typed reason. An unrelated observation gives the same decision as a fresh rebuild from shuffled input, and an older decision is refused as stale at dispatch. Tests also cover an unseeded cycle, equal-cost ties and a padded route.

**Profile before optimizing.** On a synthetic chain with Python 3.13 on one Windows host, a full rebuild took about 2 ms for 1,000 observations and 50 skills, 17 ms for 10,000 and 200, and 460 ms for 100,000 and 500. The search took 2 ms, 100 ms and 3.2 s on the same inputs. Search dominates, so incremental invalidation is not justified yet.

## Important limits

- This small state model adds positive facts. A caller can remove facts between turns by constructing a fresh view. Hypothetical delete effects, competing writes, temporal constraints and uncertain outcomes need richer modeling.
- A route is a sequence with explicit support edges. There is no parallel execution, process isolation, rollback of real effects or guarantee against arbitrary untrusted Python. The caller must change the revision whenever bindings or their semantics change. Checks sample the view at entry and before accepting effects. They cannot continuously enforce an invariant inside an external tool.
- The default cap is 128 state expansions per planning call. The example has 16 execution turns at most and a separate cumulative action budget. Search counters are diagnostics. An expansion cap is not a wall-clock or memory limit. A future external solver needs an isolated budget.
- The history policy and verifier are handwritten. The checker is a different function in the same process. The demo does not learn model parameters, infer an unknown verifier, discover a new action implementation or establish independent replication.
- Current skills have stable local toy IDs. The M1 journal makes evidence durable for one owner. Use versioned identifiers before sharing. Receipts, plans and grants here are private runtime objects, never network records.
