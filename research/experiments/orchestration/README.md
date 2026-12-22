# One counterexample and a new reader

[Native loop](../../../core/orchestration/README.md) · [Code](catalogue.py) · [Expected outcomes](outcomes.json) · [Planner comparison](../../../scripts/interop/README.md) · [Research plan](../../../docs/ORCHESTRATION_PLAN.md)

From the repository root, with Python 3.10+ and no site packages required, run

```sh
python -B scripts/orchestration_demo.py
python -B scripts/orchestration_demo.py --trace
python -B scripts/orchestration_demo.py --check
python -B scripts/orchestration_demo.py --planner fixed --check
```

The goal is a **verified preview**. A proposed draft can pass the digits check and still remove a meaningful zero. The worker proposes a value. A separate checker uses the column role to decide whether the result is acceptable. The policy records one exclusion for the rejected formatter, the observed role, the presence of a leading zero and the verifier version. The next assignment can reuse that exclusion.

| Invented case | Native observation | Action units |
|---|---|---:|
| `007` identifier, first local objection | Reject `7` and verify `007` after retry | 6 |
| `042` identifier, empty prior history | Reject `42` and retry | 6 |
| `042` identifier, remembered objection | Verify `042` on the first draft | 4 |
| `042` quantity with the same history | Verify `42` on the first draft | 3 |
| Missing field role | Ask for the missing fact | 0 |
| No grant for checking | Block the whole route | 0 |
| Formatting permission withdrawn after reading | Stop before formatting | 1 |
| Insufficient initial action budget | Dispatch nothing | 0 |
| Dictionary present but no approved reader | Ask for the field role | 0 |
| Dictionary reader and binding added | Read the dictionary, format and verify `42` | 3 |

The fixed schedule shares the inputs, permission filter, checker, objections and costs. It matches the first nine cases. It explicitly names the original reader and asks for help in the last case. Unlike the earlier stand-alone planning exercise, the additional reader here **actually runs** on invented metadata. The developer provided this skill. A more flexible fixed control could also handle it.

**What the comparison supports.** Remembering an objection changes the next choice. The ability to discover producers makes a new binding usable without editing the native search. The 6-to-4 change also occurs under the fixed schedule. It cannot establish an advantage from graph structure alone.

**What remains unmeasured.** These are deterministic regressions chosen by the authors. Costs are assigned units for actions, excluding planning, development, learning and storage. They do not establish token savings, model independence on real assignments, or general intelligence. For the proposed controlled test, see the [evaluation companion](../../../docs/CLAUDE_ROADMAP.md).
