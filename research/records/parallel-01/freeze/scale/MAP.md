# Map of the real path

Source: NovoXpertAGI `origin/main` bfa2da7e2b17604106d44aeef4b4c5d11f421743. Paths below are inside that source. The one local commit above it (bd030f5) adds data only; code is identical. `SOURCE.json` holds the file hashes.

## What an ordinary request reaches

| Request | Route | Store calls |
|---|---|---|
| `ask` (CLI, editor worker) | `v3.handle` -> `stored_graph` -> `_open_world` -> `_ask` | `World.project` at least three times: records, links (`world_bridge.relations`), rules (`composition.rules`), once more for each used rule that names its story. Then `composition.answer`. |
| `confirm`, `teach`, `withdraw` | same, `_confirm`, `_teach`, `_withdraw` | `project` one or more times to find the target, then `admit`, `promote` or `withdraw` |
| `read` | `ErgtReader.read` -> `world_bridge.store_reading` -> `_answers` | one `admit` per link, then `project` four times |
| `check` | `service.check_my_fix` on a private in-memory world | `admit` twice, no projection. Not affected by the size of a store. |
| lab harness of 01.7 to 01.9 | `store19.py`, `ask19.py` -> `disputes.py` -> `World` | `admit_evidence`, `withdraw`, `evidence`, `project` many times per gate pass, on small files (one job per file) |

Observed, not assumed: the test `test_the_command_line_request_reaches_the_index` and the row counters of the runs show which code answered.

`core/orchestration/projection.py` (`resolve`, `project_view`) and `planning.py` are another engine: planning over observations given in memory. No request on a stored graph reaches them, and nothing converts journal records into their `Observation`. They were not measured. The lab harness uses the same `World`, in an earlier copy of the file; the public copy differs by an earlier root revocation in `_floor`, a bound on support-set products, and without `rows`/`history`.

The "exact-frontier", "lean" and "chunked" options belong to the ERGT reader and its solver. None of these names exists in this source tree, and no store request reaches them. No benefit of them is claimed here. NT3 and A3 are only names of reader families on this path.

## What each operation scans (native, arm B)

| Operation | Reads |
|---|---|
| `project(owner, scope)` | **every record of the owner in all scopes**, payload included, filtered in Python; all floors of the owner; **all bindings of the file**; then `_present` per scope |
| `_present(owner, scope)` | a pass over all bound records of the file (there is no index on owner or scope) |
| `evidence` | `_present`, all binding keys, one or two projections |
| `admit`, `admit_evidence` with a root | primary keys, then every waiting record of the scope (`_settle`) and every revoked root of the scope |
| `admit_evidence` with clauses | additionally `_present` |
| `withdraw`, `remove_alias` | all records of the owner (no index on origin and lineage) |
| `revoke_root`, `promote` | primary keys |

KINTYPE there is no native incremental projection. The projection is "always rebuilt from rows", as its docstring says. Writes stay cheap; each request pays for the whole file.

## Arm C (`src/core/orchestration/index.py`)

Same file, same transaction, native tables unchanged. It keeps the live record per lineage, the state per root, a reverse list root -> records, and per watched question its result and its read set (persons expanded, rule pairs looked up, confirmations, cited checks, stories; empty reads included). A write re-derives only the touched lineages, then only the questions whose read set was touched. A question runs the unchanged native `_ask` on its bounded cone.

Full native work remains in C for: `confirm`, `teach`, `withdraw` by relation or rule name (they search with `project`; the journal-level `withdraw` does not), code-admission scopes (`odd`, counted), and a file that a native writer changed (full index rebuild, counted). Waiting records and revoked roots of a scope are still read as a list on each evidence write.

There is no authority check in `World.withdraw` or `revoke_root`: any caller can withdraw any source. The adapter of this study adds one. The exchange module checks the publisher, but only for its own records.
