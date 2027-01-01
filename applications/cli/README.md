# Command-line application

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

Provide scriptable local inspection, replay and release review with stable outcomes for automation.

| Contract | Requirement |
|---|---|
| Input | An explicit command, local workspace, selected record or file, and any required authorization. |
| Output | Structured results on standard output, diagnostics on standard error and distinct statuses for success, failed checks and invalid input. |
| Boundary | Keep inspection read-only. Refuse unintended overwrites and unapproved release operations, including in noninteractive sessions. |

## Editor adapter

The [one-request worker](editor_worker.py) and [review projection](editor_review.py) implement the [VS Code preview](../vscode/README.md) with an isolated interpreter and the existing planner. Its input and release boundaries are in the [integration plan](../../docs/CLAUDE_VSCODE_PLAN.md).

## Local example

Run `python -B scripts/orchestration_demo.py` from the repository root to inspect the [catalogue example](../../scripts/orchestration_demo.py). This is a demonstration of local planning. The general inspection and release commands above are proposed.

## Design 3.0 rehearsal

[v3.py](v3.py) follows one invented receipt case from a labelled fixture reading to one checked observation, and returns the same result as the editor route. Without `--execute` it only previews. With `--reader real` it reports that no reader is configured unless a local install exists. See [Design 3.0, section 3](../../docs/DESIGN_3.md#3-the-first-useful-session) and [what is built](../../docs/V3.md).

```sh
python -B applications/cli/v3.py status
python -B applications/cli/v3.py check --execute --implementation none
```

## Reading a text with a local ERGT reader

`v3.py read` is not a rehearsal. It sends the owner's text to the local ERGT install, stores the relations as proposals and answers a kinship question from them. Without an install it refuses, says why and exits 1. No fixture or parser can take the reader's place. Commands and output are in the [ReaderPort contract](../../docs/specifications/reader-port.md#one-request-from-the-command-line). The VS Code extension has no such command, and its package leaves out the modules this command needs.

```sh
python -B applications/cli/v3.py read a3_problem_text --text-file problem.txt
python -B -m unittest discover -s tests/integration -p test_real_read.py -v
```

`v3.py confirm`, `teach`, `ask` and `withdraw` work on the stored relations. A person confirms a relation or teaches a rule, and the name given with `--by` is recorded. Nothing is confirmed automatically. `withdraw --story` takes a story back together with its renamed copies and the rules taught on it. A copy that another program stored under a new origin is on hold until a person uses `release`. `share` and `receive` pass [one rule to another person](../../docs/specifications/shared-rule.md) in a file. `key` is an experiment with [signed files](../../docs/specifications/shared-rule.md#sign-files-experimental). See the [full sequence](../../docs/specifications/reader-port.md#confirm-teach-ask-and-withdraw).

```sh
python -B -m unittest discover -s tests/integration -p test_graph_commands.py -v
```

## Patch preview on invented deliveries (M3)

[preview.py](preview.py) asks for a deduplication patch that suppresses a repeat delivery and keeps every distinct intention, using the invented events of the [duplicate-message trial](../../core/world-model/trial.py). Candidate rules are data, a list of visible fields. A fixed interpreter applies them and a [separately authored check](../../adapters/test_runners/fixture.py) replays the cases. Nothing is written to any project and no project code runs.

```sh
python -B applications/cli/preview.py                      # dry run, dispatches nothing
python -B applications/cli/preview.py --approve            # run the synthetic workers
python -B applications/cli/preview.py --approve --budget 8
python -B applications/cli/preview.py --approve --require-unstable
python -B -m unittest discover -s tests/integration -p test_coding_preview.py -v
```

| Run | Outcome | Units |
|---|---|---:|
| Dry run | Shows missing facts, the planned route, permitted workers, budget and the first patch | 0 |
| Approved | `by-item` loses an intention in `different-intents`, `by-key` loses one in `reused-key`, `by-key-item` is verified | 11 |
| Approved again with the [M1 journal](../../core/orchestration/journal.py) | Both objections are replayed, so the verified rule is drafted first | 5 |
| Budget 8 | Stops after two rejections, with the remaining route unaffordable | 7 |
| `unstable-key` also required | Its visible input equals `different-intents` with a different expectation. Asks for a distinction before drafting | 1 |

Tests also cover cancellation before and during a check (the late result is discarded and still charged), a missing test permission, exhausted candidates with typed gaps and an immutable task input. **Limits.** Three handwritten candidates and five invented cases. The verified rule assumes a stable key per intent. Workers are trusted in-process functions. Real tools need reviewed isolation, bounded I/O and approval of each external effect.

## First acceptance test

Replay a passing case, a failing case and a malformed packet. Confirm distinct exit statuses and verify that only the first two leave test observations. Inspecting those observations must create no extra run.

See also [evidence records](../../protocols/evidence/README.md) and [data boundaries](../../privacy/data-boundaries/README.md).
