# ReaderPort · JSON contract between the core and a private reader

[Design 3.0](../V3.md) · [Adapter](../../core/orchestration/reader.py) · [Tests](../../tests/unit/test_reader.py) · [Exchange boundary](README.md)

**Version 1, Implemented on the adapter side.** A reader is a separate local program. The core sends one request on standard input and reads one response from standard output. No reader code, weights or data enter this repository. The reader's own license applies to it.

## Locating a reader

Set `NOVOX_ERGT_HOME` to an absolute folder that contains `ergt_reader.py`. The adapter runs it as `python -I -B ergt_reader.py` with a minimal environment, the folder as working directory and a 30 second timeout. It never imports the reader into the core process.

| Situation | Adapter result (`provider`, `status`, `reason`) |
|---|---|
| Variable unset | `unavailable`, `unavailable`, `not_configured` |
| Relative path | `unavailable`, `unavailable`, `home_not_absolute` |
| Folder or entry missing | `unavailable`, `unavailable`, `not_installed` |
| Non-zero exit, timeout, malformed JSON | `unavailable`, `unavailable`, `reader_failed` / `timeout` / `malformed_response` |
| Unknown response schema | `unavailable`, `incompatible`, `response_schema` |
| Version not accepted by the caller | `unavailable`, `incompatible`, `reader_version` |
| Reader declines the task | `unavailable`, `unsupported_task`, the reader's reason |
| Valid reading | `ergt`, `proposed`, the reader's reason |

No row falls back to a fixture.

## Request `novoxpert.reader.request/1`

```json
{"schema": "novoxpert.reader.request/1",
 "task": "kinship_text",
 "region": {"source": "story-1", "text": "...", "start": 0, "end": 42},
 "context": {},
 "accept_readers": ["ergt-nt3/example"]}
```

`accept_readers` is `null` or the list of reader versions the caller can use.

## Response `novoxpert.reader.response/1`

```json
{"schema": "novoxpert.reader.response/1",
 "status": "proposed",
 "reason": "short machine code",
 "reader": {"family": "ergt-nt3", "version": "ergt-nt3/example",
            "fingerprint": "sha256:...", "tasks": ["kinship_text"]},
 "reading": {"source": "story-1",
             "bindings": [{"head": "e0", "tail": "e1", "relation": "mother",
                           "span": [0, 29], "score": 0.97}],
             "alternatives": [],
             "unresolved": []}}
```

- `status` is one of `proposed`, `unavailable`, `unsupported_task`, `incompatible`, `invalid_request`. `reading` is present only with `proposed`.
- A binding is directed and typed. `span` indexes the request text. `score`, when given, lies in [0, 1] and is comparable only within one reader version.
- `alternatives` holds competing binding sets. `unresolved` names what could not be bound, for example `issuer:msg:1`. Either makes the reading ambiguous, and the core keeps both readings apart.
- Unknown fields, spans outside the text and a `source` that differs from the request are refused.
- Dense pair tensors are never sent or stored.

## Providers

| Provider | Selected by | What it is |
|---|---|---|
| `fixture` | An explicit `FixtureReader` in rehearsals | A test double. Never for user input, scores or release evidence. |
| `ergt` | `reader_for("real")` and `NOVOX_ERGT_HOME` | The private ERGT install described below. |
| `ast-baseline` | Direct use of [`AstBaselineReader`](../../adapters/readers/ast_baseline.py) only | A **non-learned** rule over Python's `ast` module for the task `python_duplicate_filter`. It is not ERGT and not a learned reader. `reader_for` never returns it, and it never replaces a missing ERGT install. |

The AST baseline parses and never executes the code it reads. It accepts one Python function that keeps the first record of each key: empty `seen` and output containers, one `for` loop over a parameter, then a return of the output. The loop is written as `if key in seen: continue` or as `if key not in seen:`. It returns typed spans as `type` bindings (`record`, `position`, `key`, `field:i`, `condition`, `insert_key`, `append_record`) and the relations `provides`, `component_i`, `tested_by`, `stored_by`, `emitted_by` and `guards`. Each span indexes the request text in characters. The match is syntactic. It assumes that field reads have no side effects and that keys are hashable. Any other shape gives `unavailable` with a reason such as `syntax_error:line_3` or `unsupported_shape:expected_one_loop:line_2`. Other tasks give `unsupported_task`. Every answer passes the same `check_response` validator as ERGT answers. It also runs as a contract program, `python -I -B adapters/readers/ast_baseline.py`. It is the baseline that a learned code reader must beat on AST-defined targets ([tests](../../tests/unit/test_ast_reader.py)).

## Private install on the owner's machine

The owner keeps a wrapper outside every repository. It verifies the pinned NT3 checkpoint, the frozen `ergt_text` files and the locked runtime against the NT3 protocol digests, without deserializing anything. At the migration it answers `unsupported_task` for every task except `kinship_text`, and `unavailable` with `dependency_missing:torch` for kinship text on a host without PyTorch. The bridge from a region to the NT3 input format is not built.
