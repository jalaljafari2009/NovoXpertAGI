# A local decision loop

[Architecture](../../docs/architecture/README.md) · [Engineering plan](../../docs/ORCHESTRATION_PLAN.md) · [Demonstration](../../research/experiments/orchestration/README.md) · [Source decisions](../../docs/architecture/SOURCE_MAP.md)

**Implemented as a bounded research prototype.** A caller supplies a goal and a view of the world. Skills describe what they can change. The planner can discover a new route after a local owner adds a suitable implementation. The demonstration uses pure in-process functions on invented data.

## Call flow

| Interface | Responsibility |
|---|---|
| [Skill, View, Route, Decision](model.py) | Immutable sets of accepted facts, disputed facts, goal conditions, current grants, approved bindings, local exclusions, revision and budget. A skill declares needs, invariants, predicted effects, a capability, a verifier reference and positive action units. |
| [project](planning.py) | Index producers by effect. Walk backwards through the unmet conditions. A missing seed cannot be manufactured by a cycle. An absent fact is unknown. Disputes require a separate resolution. |
| [decide and validate](planning.py) | Run bounded uniform-cost search over positive effects by default. Validate the proposed identifiers, permissions, conditions, contribution to the goal and cost. Rebuild a dependency graph even for an external proposal. Report typed gaps if blocked. |
| [dispatch](../../agents/orchestrator/dispatch.py) | Recheck the view and all required bindings, call the first worker and its checker, and return a receipt. No later step is implicitly authorized. A changed snapshot invalidates the receipt. |
| [LocalHistory](evidence.py) | A deduplicated, in-memory set of exclusions by skill, scope and verifier. In this experiment a rejected formatting result narrows the next choice. Exceptions and permission failures do not count as contrary evidence. |
| [preview](../../research/experiments/orchestration/catalogue.py) | Stage observations, replan, and finish only on a checked goal. No raw input or private project is read. |

```sh
python -B scripts/orchestration_demo.py --trace
python -B -m unittest discover -s tests/unit -p test_planning.py -v
python -B -m unittest discover -s tests/integration -p test_dispatch.py -v
```

The planner and dispatcher consume **trusted local Python objects**. A solver proposes IDs only. The planner never executes an action. No supplied string is evaluated as code. Core modules import no vendor packages. The [optional comparator](../../adapters/goapauto_bridge/README.md) stays outside this path.

## Important limits

- This small state model adds positive facts. A caller can remove facts between turns by constructing a fresh view. Hypothetical delete effects, competing writes, temporal constraints and uncertain outcomes need richer modeling.
- A route is a sequence with explicit support edges. There is no parallel execution, process isolation, rollback of real effects or guarantee against arbitrary untrusted Python. The caller must change the revision whenever bindings or their semantics change. Checks sample the view at entry and before accepting effects. They cannot continuously enforce an invariant inside an external tool.
- The default cap is 128 state expansions per planning call. The example has 16 execution turns at most and a separate cumulative action budget. Search counters are diagnostics. An expansion cap is not a wall-clock or memory limit. A future external solver needs an isolated budget.
- The history policy and verifier are handwritten. The checker is a different function in the same process. The demo does not learn model parameters, infer an unknown verifier, discover a new action implementation or establish independent replication.
- Current skills have stable local toy IDs. Use versioned identifiers and a durable evidence store before sharing. Receipts, plans and grants here are private runtime objects, never network records.
