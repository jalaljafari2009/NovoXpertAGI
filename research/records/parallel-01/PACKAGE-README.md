# NovoXpertAGI-Parallel-01, return package

**Open `NovoXpertAGI-Parallel-01-Return-P01-20261229-core.zip` first.** The zips of this return:

| Zip | Holds | Size |
|---|---|---|
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-core.zip` | README, reports, code, replay, manifest, corrections: open this first | |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-seed.zip` | rows of the seed lane | 73.8 MB |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-scale.zip` | rows of the Scale lane | 0.6 MB |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-v110.zip` | rows of the Brain 01.10 lane | 46.8 MB |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-coll.zip` | rows of the collective lane | 45.4 MB |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-integ.zip` | rows of the integrated run | 1.0 MB |

Extract the core and any lanes into one place; they all fill the same folder `NovoXpertAGI-Parallel-01-Return-P01-20261229`. Then run one command, with Python 3.10 or newer and nothing else:

    python -I NovoXpertAGI-Parallel-01-Return-P01-20261229/replay/replay.py

A lane whose zip you did not extract is reported as NOT PRESENT, never as passed. A missing or changed file in a lane that you did extract is an error. Exit codes: `replay/README.md`.

Aliases keep rows free of words and are not a protection: a reader can complete the rule table inside a block.

## Before you read the numbers of Brain 01.10

- Decision: FEASIBILITY_ONLY at p = .05 and at p = .20. The slot interval touches 0, so the result is fragile. The gate for real origins is NOT_TESTED. Deployment and durable writes are blocked.
- All replies are simulated by a channel model; no real checker was asked. D, the harm avoided by two independent checkers against one shared source, is .014857 at p = .05 and .055075 at p = .20. That is 98 % and 93 % of the largest value that the model allows, so it mostly shows the assumption.
- Checker B equals the family relation by construction.
- D is a mean over 9 blocks: 7 above 0, none below, 2 at 0. The two at 0 (S07 and S13) hold lessons without a usable probe and count with value 0.
- `power_at_03_with_absent_as_zero` = 1.0 in `rows/v110/feasibility.json` has no meaning.
- The first development design was closed unread; only its counts are here.

## What is where

- `STATUS.json`: state of every lane.
- `REPORT.md`: the short report.
- `rows/<lane>/`: complete row-level results without story text, names or words. Every slot-pair block has its own aliases; an alias of one block means nothing in another.
- `replay/`: recomputes the results from the rows; `replay/README.md` says what and what not.
- `code/`: the programs of every lane as text. Local paths, relation words and names were replaced in them; `REPLACED-LINES.json` lists every such line. They are for reading; the replay does not use them.
- `freeze/`, `design/`, `telemetry/`: frozen plans, corrections, designs, time and memory logs.
- `LEFT-OUT.json`: what is not here, and why. `WAITS.json`: what a draft still lacks; empty in the final package. `MANIFEST.json`: size and sha256 of every lane zip and of every file.
