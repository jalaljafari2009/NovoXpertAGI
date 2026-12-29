# Provenance

The records come from the project's private research repository. Its history is not merged here, because it also holds material that cannot be published. This page connects the two.

## Private commits

Times are the commit times, UTC+03:30.

| Private commit | Time | Studies | Public folder |
|---|---|---|---|
| `a691904` | 2026-12-24 23:12:50 | Code-reader studies up to Branch Reader 02 | [code-readers](code-readers/README.md) |
| `367f007` | 2026-12-27 22:58:25 | Branch Reader 03, engine optimization, LEARN01, LEARN02, LEARN02-B, Brain 01.1, 01.2T | [branch-reader-03](code-readers/branch-reader-03/README.md), [engine-optimization](engine-optimization/README.md), [learn01](learn01/README.md), [learn02](learn02/README.md), [learn02b](learn02b/README.md), [brain-01.1](brain-01.1/README.md), [brain-01.2T](brain-01.2T/README.md) |
| `5ce6958` | 2026-12-28 00:34:28 | Brain 01.3, 01.4 and 01.4R | [brain-01.3](brain-01.3/README.md), [brain-01.4](brain-01.4/README.md) |
| `4e2c966` | 2026-12-28 01:26:08 | Brain 01.5 | [brain-01.5](brain-01.5/README.md) |
| `c1c9f11` | 2026-12-28 02:26:56 | Brain 01.6 | [brain-01.6](brain-01.6/README.md) |
| `4534e46` | 2026-12-28 03:35:53 | Brain 01.7 | [brain-01.7](brain-01.7/README.md) |
| `2e3a2e8` | 2026-12-28 11:03:42 | Brain 01.8 | [brain-01.8](brain-01.8/README.md) |
| none | package finished on 2026-12-28 | Brain 01.9 | [brain-01.9](brain-01.9/README.md) |
| none | package finished on 2026-12-29 | Parallel-01 | [parallel-01](parallel-01/README.md) |
| none | study folders, 2026-12-23 and 24 | Rows and results of ten code-reader studies, Test 2 and the restored rule | [code-readers](code-readers/README.md), [kinship-reading](kinship-reading/README.md) |
| none | pilot folder, 2026-12-23 | Persistent geometry | [persistent-geometry](persistent-geometry/README.md) |

Brain 01.9 was copied from its finished local package and was not in a private commit at that time. `SOURCES.json` marks it `local package, 2026-12-28`. Parallel-01 was copied in the same way and is marked `local package, 2026-12-29`. The files of the persistent-geometry pilots were copied from their local folders and are marked `local pilot folder, 2026-12-23`, the day of the runs. No plan was frozen by hash for them. Later the rows and results of older studies were added from their local folders, marked `local study folder` with the day of the runs. Where one public file was made from several, `source` names all of them and `source_sha256` is the digest of their list, one line `digest  path` for each.

All other files were copied from `2e3a2e8` (branch `records/brain-sessions`) and `dbd1dd0` (branch `main`). A bundle of the whole private repository is kept offline. Its SHA-256 is `2adcadd3bcd13fe48935ed910bf510414aba022abc3f58afbe0ef30dd38ef79e`. The commit and bundle identifiers let the project show an unchanged history later. They are not proof for an outsider today.

## Where each verdict comes from

`R/` is `research/private/records/` at `2e3a2e8`, `M/` is `research/record/` at `dbd1dd0`.

| Study | Source of the verdict |
|---|---|
| LEARN01 | `R/optimization06/learn01/RESULTS.md` |
| LEARN02 | `R/optimization06/learn02/RESULTS.md` |
| LEARN02-B | `R/optimization06/learn02b/RESULTS-B.md` |
| Engine optimization | `R/optimization06/deliverables/ERGT-OPTIMIZATION-REPORT.md` and `ERGT-PERFORMANCE-COMPARISON.md` |
| Brain 01.1, 01.2T, 01.3 | `R/brain01.1/return/NOTE.md`, `R/brain01.2T/return/NOTE.md`, `R/brain01.3/return/NOTE.md` |
| Brain 01.4 to 01.8 | `R/brain01.4/return/NOTE-01-4.md`, `R/brain01.5/return/NOTE-01-5.md`, `R/brain01.6/return/NOTE-01-6.md`, `R/brain01.7/return/NOTE-01-7.md`, `R/brain01.8/return/NOTE-01-8.md` |
| Brain 01.9 | `NOTE-01-9.md` of the local package, with `data/decision.json` and section 7 of `PLAN-19.md` |
| Parallel-01 | `REPORT.md` and `STATUS.json` of the local package |
| Brain 01.8, corrections | `R/brain01.8/corrections/2026-12-28-REVIEW-01-8.md` |
| Seed 01, Seed 02 | `M/earlier-runs/seed01/SEED_REPORT.md`, `M/earlier-runs/seed02/DEVIATIONS.md` |
| Seed Brain 01 to 03 (summaries only) | `M/earlier-runs/seedbrain01/NOTE.md`, `seedbrain02/NOTE.md`, `seedbrain03/NOTE.md` |
| XR Control 01, XR Head 01 | `M/earlier-runs/xr-control-01/XR-CONTROL-01-NOTE.md`, `M/earlier-runs/head01/NOTE.md` |
| Bridge, AI Review, Induce, Live Fact, Transfer 01 | `M/earlier-runs/<bridge01, aireview01, induce01, livefact01, transfer01>/NOTE.md` |
| Branch Reader 01, 02 | `M/work/branch01/RESULTS.md`, `M/work/branch02/RESULTS.md` |
| Branch Reader 03 | `R/lead/work/branch03/RESULTS.md` |
| Kinship text and Test 2 (summary) | `R/lead/state/events/000003.json`, `000004.json`, and the cards NT3-Rule and TESTS-02 in `R/lead/state/findings/` |
| Persistent geometry | [NOTE.md](persistent-geometry/NOTE.md) and the rows beside it. The first summary came from `R/audit05/parts/AB.md`, and the Persistent-v2 rows of `R/audit05/FINDING-STATUS.csv` |
| Reader in the application (summary) | `R/audit05/ERGT-NOVOXPERTAGI-INTEGRATION-AUDIT.md`, `R/audit05/parts/CDE.md`, `R/lead/state/events/000012.json`, `000013.json`, `R/optimization06/deliverables/NOVOXPERTAGI-RUNTIME-INTEGRATION.md` |
| XR Round 01 (summary) | cards XR-Round-01 in `R/lead/state/findings/` and `R/audit05/FINDING-STATUS.csv` |
| Earlier engine pilots (summary) | `R/audit05/parts/AB.md` and the CPU rows of `R/audit05/FINDING-STATUS.csv` |

`SOURCES.json` lists every copied file: public path, source path, commit, SHA-256 of the source and of the public file, and the kind of edit (`paths`, `content` or `reduced`).

## Was the plan written before the result?

**What the commits show: nothing about the order.** A private commit usually holds plan and result together. It only shows that both existed at that time.

**What the freeze files show.** Before a panel was read, the project hashed the plan, the code and the data into a `FROZEN` file. A plan listed below has exactly the bytes named in that file. Anyone can compare:

```sh
sha256sum research/records/brain-01.7/PLAN-17.md
grep -A1 PLAN-17 research/records/brain-01.7/run/FROZEN.json
```

| Freeze file | Published plans with the same bytes | Other files with the same bytes | Hashes in the file |
|---|---|---:|---:|
| `brain-01.1/run/F-FROZEN.json` | [ARM-G.md](brain-01.1/ARM-G.md), [NEXT-RULE.md](brain-01.1/NEXT-RULE.md), [PLAN-11.md](brain-01.1/PLAN-11.md) | 2 | 14 |
| `brain-01.1/run/FROZEN-E.json` | [PLAN-11.md](brain-01.1/PLAN-11.md) | 6 | 18 |
| `brain-01.2T/run/FROZEN.json` | [PLAN-12.md](brain-01.2T/PLAN-12.md) | 6 | 26 |
| `brain-01.3/run/FROZEN.json` | [PLAN-13.md](brain-01.3/PLAN-13.md) | 6 | 26 |
| `brain-01.4/run/FROZEN.json` | [PLAN-14.md](brain-01.4/PLAN-14.md) | 11 | 37 |
| `brain-01.5/run/FROZEN.json` | [PLAN-15.md](brain-01.5/PLAN-15.md) | 12 | 41 |
| `brain-01.6/AMENDMENT-1.sha256` | [AMENDMENT-1.md](brain-01.6/AMENDMENT-1.md) | 0 | 4 |
| `brain-01.6/run/FROZEN.json` | [PLAN-16.md](brain-01.6/PLAN-16.md) | 8 | 35 |
| `brain-01.7/run/FROZEN.json` | [PLAN-17.md](brain-01.7/PLAN-17.md) | 25 | 47 |
| `brain-01.8/run/FROZEN.json` | [PLAN-18.md](brain-01.8/PLAN-18.md) | 14 | 51 |
| `brain-01.9/run/FROZEN.json` | [PLAN-19.md](brain-01.9/PLAN-19.md) | 21 | 33 |
| `code-readers/branch-reader-01/FROZEN.sha256` | [AMENDMENT-1.md](code-readers/branch-reader-01/AMENDMENT-1.md) | 14 | 22 |
| `code-readers/branch-reader-02/FROZEN-resume.sha256` | [AMENDMENT-2.md](code-readers/branch-reader-02/AMENDMENT-2.md), [PLAN.md](code-readers/branch-reader-02/PLAN.md) | 12 | 19 |
| `code-readers/branch-reader-02/FROZEN.sha256` | [AMENDMENT-2.md](code-readers/branch-reader-02/AMENDMENT-2.md), [PLAN.md](code-readers/branch-reader-02/PLAN.md) | 11 | 18 |
| `code-readers/branch-reader-03/FROZEN-58min.sha256` | none | 6 | 26 |
| `code-readers/branch-reader-03/FROZEN.sha256` | none | 7 | 26 |
| `engine-optimization/FROZEN.json` | none | 0 | 2 |
| `learn01/FROZEN.json` | none | 5 | 10 |
| `learn02/FROZEN.json` | [PREREG.md](learn02/PREREG.md) | 5 | 9 |
| `learn02b/FROZEN.json` | [PREREG-B.md](learn02b/PREREG-B.md) | 3 | 22 |

This shows that the published plan is the frozen one. It does not prove **when** the freeze file was written. The recorded times are:

| Study | Freeze | Other evidence |
|---|---|---|
| LEARN01 | 2026-12-24T21:01:15Z | `RESULTS.md` names the same time |
| LEARN02 and LEARN02-B | 2026-12-27T15:05:57Z | |
| Brain 01.1 to 01.6 | no time in the file | order of entries in `run/LEDGER.jsonl`. From 01.4 on the file states `panel_exists: false` |
| Brain 01.7 | 2026-12-28T03:14:29 | check at 03:21:06: 50 files, 0 changed. Times in `LEDGER.jsonl` |
| Brain 01.8 | 2026-12-28T04:13:24 | check at 04:24:29: 54 files, 0 changed. Times in `LEDGER.jsonl` |
| Brain 01.9 | 2026-12-28T11:37:08 | check at 13:33:32: 33 files, 0 changed. The recount found the question trees written 12:21 to 12:43, before the first scoring at 13:09:14 |
| Parallel-01 | 2026-12-29: seed 05:36:58, collective 06:07:07, Brain 01.10 06:48:27, integration 14:05:08. Shared code 2026-12-28T16:49:49 | The four learning plans are in their freeze files by digest. Words and paths were replaced in the published plans, so their digests cannot be checked from here |

**Limits.** All clocks and files were on the project's own machine. No outside party stamped them. A reader has to trust the project on the order, or treat the results as exploratory. Hashes of files that are not published, or whose local paths were replaced, cannot be checked from here. For LEARN01, Branch Reader 01 and 03 the plan itself is such a file.

**From now on** a plan and its hash should be public before the panel is read. Then the public commit shows the order.
