# Parallel-01: a planned pair of questions, two checkers, four sites, many records, one joined run

**Verdict as recorded.** The planned pair of questions: **no gain shown**. Sharing lessons between sites: **equivalence not shown**, and "not worse" not shown either. Two checkers (Brain 01.10): **feasibility only**. Storage: ordinary changes and questions meet the frozen targets at 100,000 records, a change to a source that most rules rest on does not stay fast. **Deployment is blocked in every learning lane.** Run on 28 and 29 December 2026.

**Everything that answers a question here is simulated.** One generator and one rule table stand behind every reply. No origin was real, no user took part, and nobody else has reproduced a run. The recounts and the replay are our own checks and not a replication.

`FEASIBILITY_ONLY` means that the development data could not promise enough power before the freeze. Such a number describes this panel and decides nothing, however clear it looks.

## Questions and results

| Lane | Question | Result |
|---|---|---|
| Seed Brain 01 | Does choosing two questions as a pair beat choosing the first by itself (`split`)? | **NO_GAIN_SHOWN**, FEASIBILITY_ONLY. Pair minus split +0.0321 points per target, block interval +0.0135 to +0.0534, slot interval -0.0010 to +0.0759. 10 harmful moves. The second reader is INCONCLUSIVE: +0.0247 |
| | Does a lesson from two checked questions help at all? | Split minus no lesson +0.1280, block interval +0.0924 to +0.1658, 2 harmful moves. FEASIBILITY_ONLY |
| Brain 01.10 | How much harm do two independent checkers avoid against one shared source? | FEASIBILITY_ONLY. +0.0149 at 5 % false sources and +0.0551 at 20 %. Both slot intervals touch 0. This is 98 % and 93 % of the most that the channel model allows, so it mostly shows the assumption. Checker B equals the relation by construction |
| Collective 01 | Do lessons from three other sites serve as well as own learning? | **EQUIVALENCE NOT SHOWN**. Mean +0.0004, block interval -0.0373 to +0.0369, margin 0.03. 139 right answers became open. Four processes on one computer are not four users |
| | What stays after a late withdrawal? | The flat table still served **342 answers** that had lost their support (111 in the separate complementary stratum). The graph served 0. 336 of the 342 were still true, 5 were wrong and 1 answered a question without an answer: they lacked support, which is not the same as being false. The first report compared the graph with itself here. The public recount compares it with a brain without any lesson and gives the same numbers |
| | Does the exchange survive disorder? | 102 of 102 cells correct, 10,200 runs with 17 failure types, 0 failed. Delivery orders are not independent trials |
| Scale 01 | Can the evidence store grow to 100,000 records? | Yes for ordinary work with the scoped index: 95 % of local changes within 138 ms and of repeated questions within 16 ms. **No for a change to a hub source**: about 8 s at the median, at most 14 s, with the write lock held. The native store decides the same and needs about 26 s for one question |
| Integration | Does the whole chain run once, from question to withdrawal? | A case study of one block, no interval. 9 open answers became right and **1 became wrong** in 48 targets |

A slot is a hidden rule. All blocks are built from nine slots, so the slot interval is the more careful one.

## Failures and limits

- **A registered check failed.** In the cold start of the persistent seed, 4 of 144 answers differ from the solver. The frozen program added the mirrored key of a rule that has only one key in the table. A corrected copy gave 0 of 144. It was run post hoc and does not replace the failed check. The same cause gave 1 wrong answer in 48 in a first development run of the integration.
- **The persistent seed also served 2 wrong answers**, beside 99 right and 7 open. It had admitted 7 rules, all right.
- **A product defect was found.** After the check behind a taught rule was withdrawn, the answers of that rule stayed, 3 at each of three sizes. **It was fixed later in `main`** by [pull request 45](https://github.com/jalaljafari2009/NovoXpertAGI/pull/45) ([T37](../../../docs/TASKS.md)). This study measured the older commit `bfa2da7`, and nothing here was run again on the repaired code.
- **A second defect is open.** The store accepts a late copy of a withdrawn event under a new origin ([T47](../../../docs/TASKS.md)). Only a check of the integration lane noticed it.
- **Deferred updates for hub sources are EXPLORATORY and POST HOC.** The commit took 89 ms instead of 8,670 ms at the median, but the work is moved and not saved: change and catch-up together took 2.0 times as long.
- **The first design of Brain 01.10 filled 1 of 6 development blocks.** It was closed unread and replaced before the freeze.
- **11 arm episodes of the collective lost their lesson** because the reader misread links. The field `all_identity_checks_zero` reads false for `main` by a labelling error. The registered identity checks are 0, and the output is kept as produced.
- **The integration says nothing about `pair`.** Both rules chose the same questions there, and its planned conflict could not run on the main panel.
- Not done: a real checker, feedback of real users, training (0 usable private traces were checked, so 0 were admitted), 1,000,000 records.

## What is in Git and what is not

| Where | What |
|---|---|
| This folder | reports, plans, corrections, designs, code of the lanes, replay code, main result files, time and memory logs. 239 files of the package |
| [`research/data/parallel-01`](../../data/README.md) | the smaller rows of all lanes, compressed, under CC BY-NC 4.0 |
| [Release `data-parallel-01`](https://github.com/jalaljafari2009/NovoXpertAGI/releases/tag/data-parallel-01) | six zips with the package, among them 13 large panels with the reader scores, up to 94 MB each. Names, sizes and digests are in [RELEASE-ASSETS.md](../../data/RELEASE-ASSETS.md#parallel-01) |

## Check it

**From Git alone.** This recomputes the headline numbers above from the rows, without a model or a network:

```sh
python -B research/data/check_data.py --numbers
```

**The full replay needs all six zips.** It cannot run from this folder, which has neither the panels nor the file layout of the package. Extract the zips into one place and run, with Python 3.10 or later:

```sh
python -I NovoXpertAGI-Parallel-01-Return-P01-20261229/replay/replay.py
```

It takes about three minutes. **Exit code 3 is the expected end**: 259 checks are equal, and five recorded failures of the runs are listed as KNOWN FAILURE. The digest must be `9c30ed134ab74bbf8b1b5a4a4c3a889c341414fd8d5b9f4945faa2b44bd06a06`. This is a table replay from stored reader scores. The reader, the stores and the site processes are not started again.

## Files

- [REPORT.md](REPORT.md) and [STATUS.json](STATUS.json): report and state of every lane, as delivered. They call both product defects open, which was true on that day. `STATUS.json` limits the package to review until the project owner decides otherwise.
- [PACKAGE-README.md](PACKAGE-README.md): the README of the package. It describes the complete package and names a `replay/README.md` that was never written. The replay is explained at the top of [replay.py](replay/replay.py).
- [design](design/OVERVIEW.md): the designs, written before the runs.
- `freeze/`: plan, freeze file and corrections of each lane: [seed](freeze/seed/PLAN.md), [Brain 01.10](freeze/v110/PLAN.md), [collective](freeze/coll/PLAN.md), [integration](freeze/integ/PLAN.md), Scale ([report](freeze/scale/REPORT.md), [corrections](freeze/scale/CORRECTIONS.md)).
- `results/`: totals, contrasts and intervals, copied from `rows/` of the package.
- `code/`: programs of the lanes, for reading. `code/checks/` holds the recounts, by the same project.
- [code/scale/scale-01.patch.txt](code/scale/scale-01.patch.txt): the scoped index, made against `bfa2da7`. The text still applies to `main` at `714d70f`, but 5 of its 8 tests then stop with an error, because questions now read the origins of a rule. It has to be ported ([T45](../../../docs/TASKS.md)).
- [MANIFEST.json](MANIFEST.json): size and digest of every file of the package. [LEFT-OUT.json](LEFT-OUT.json): what the package leaves out, and why.

**Changed words.** In the package, paths became `<local>`, and relation words were replaced. The replacement also hit the ordinary word "so" at many places, which now reads `KINTYPE`. The files are kept as delivered, so that their digests match the manifest. [REPLACED-LINES.json](REPLACED-LINES.json) lists every such line.

**Left out here.** The programs that made the package (`code/return/`, with the patterns of the private scan), a cover message and an empty list. In `code/seed/intake.py` and `design/OVERVIEW.md` one private identifier became `<finding>`. Every other file has the bytes of the package.
