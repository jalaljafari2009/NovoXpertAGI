# world-index-1: one request no longer reads the whole journal

[Index](../../../core/orchestration/index.py) · [World journal](../../../core/orchestration/world.py) · [Task board](../../../docs/TASKS.md) · [Parallel-01, the study before it](../../records/parallel-01/README.md)

**Result.** With 100,000 records one question takes 48 ms instead of 442.3 s. The time no longer grows with the size of the journal. The answers are the same with and without the index in every compared case.

**Four commands are still slow:** `draft` for a question without an answer, `pursue`, `install` and `receive` read the whole journal. At 10,000 records that is about 12 s for `draft` and 18 s for `pursue`.

## Times

**Everything on this page was measured on commit e25f2d6,** on 31 December 2026. Later commits only merge `main` and change this page. Five measurements overlapped with other work on the computer and were repeated alone: the three with the index, 1,113 records without it, and the waiting times. The one with 100,109 records without the index overlapped for about 40 seconds of its 82 minutes and was not repeated.

Median of one operation, without → **with** the index:

| Median | 1,113 records | 10,111 records | 100,109 records |
|---|---:|---:|---:|
| One question (`ask`) | 1.9 s → **48 ms** | 35.8 s → **49 ms** | 442.3 s → **48 ms** |
| `confirm` one relation | 344 ms → **31 ms** | 5.1 s → **37 ms** | 61.5 s → **32 ms** |
| Store one record | 13 ms → **17 ms** | 12 ms → **17 ms** | 11 ms → **16 ms** |
| `withdraw` one relation | 430 ms → **33 ms** | 6.9 s → **36 ms** | 72.5 s → **34 ms** |
| Store one record, after the owner withdrew a source | 30 ms → **18 ms** | 218 ms → **20 ms** | 3.6 s → **19 ms** |
| Store one record, after a participant took a source back | 109 ms → **18 ms** | 1.3 s → **21 ms** | 12.9 s → **18 ms** |
| One question, after both withdrawals | 5.2 s → **108 ms** | 59.9 s → **113 ms** | 958.0 s → **121 ms** |

| 95 % within, with the index | 1,113 | 10,111 | 100,109 |
|---|---:|---:|---:|
| One question (`ask`) | 61 ms | 96 ms | 79 ms |
| `confirm` one relation | 261 ms | 1.7 s | 722 ms |
| Store one record | 23 ms | 20 ms | 18 ms |
| `withdraw` one relation | 93 ms | 61 ms | 49 ms |
| Store one record, after the owner withdrew a source | 157 ms | 24 ms | 22 ms |
| Store one record, after a participant took a source back | 20 ms | 25 ms | 31 ms |
| One question, after both withdrawals | 133 ms | 127 ms | 159 ms |

- The first `confirm` of each run takes 0.3 to 1.7 s, because Python loads more modules for it. That run is the 95 % value of this row.
- **Storing one plain record got slower at every size,** by about 5 ms, because the index is written too.
- **The version without the index is a smaller sample.** An operation stops after 60 s, but not before 3 runs: at 100,000 records 3 to 20 runs per operation, at 10,000 records 3 to 20, at 1,000 records 12 to 20. With the index there are always 20.
- **An earlier measurement found two slow places,** and both are repaired. `confirm` without an index asked for the origin of every stored relation. A query that looks for contradictions read every record first, and with it a `draft` without an answer took 81 to 87 s at 10,000 records. That measurement is not used here.

## File size and the first write

| Records | File before | File after | Building the index, once |
|---:|---:|---:|---:|
| 1,113 | 1.5 MB | 1.8 MB | 0.15 s |
| 10,111 | 13.0 MB | 15.5 MB | 1.30 s |
| 100,109 | 128.2 MB | 153.1 MB | 16.46 s |

The first write builds the index in one transaction. The file grows by about a fifth. I had expected twice the size.

## Two cases from reviews

A participant took one source back and then stores more sources, each with one relation:

| Records stored after the takeback | All, without → with | One of the last 50, without → with |
|---:|---:|---:|
| 300 | 8.6 s → **5.3 s** | 42 ms → **20 ms** |
| 600 | 31.0 s → **11.6 s** | 77 ms → **20 ms** |
| 1,200 | 118.5 s → **24.5 s** | 168 ms → **22 ms** |

One person has many children, each with a child, and every relation is stored in both directions:

| Children | Records | Question with an answer, without → with | Question without one, without → with |
|---:|---:|---:|---:|
| 100 | 1,320 | 3.8 s → **144 ms** | 2.6 s → **109 ms** |
| 200 | 2,620 | 11.6 s → **279 ms** | 5.9 s → **312 ms** |
| 400 | 5,220 | 14.2 s → **225 ms** | 8.7 s → **220 ms** |

With the index the time still depends on the number of relatives, though not evenly in these five runs each, because the question passes through the person with many relatives, and their relations are read.

The journals and answers of both ways were compared in both cases and are equal.

## Waiting beside a slow command

A second process withdraws something unrelated while a command runs, without → **with** the index:

| 10,000 records | The command alone | `withdraw` beside it | Refused with `world_busy` |
|---|---:|---:|---:|
| `ask` | 25.5 s → **76 ms** | 30.6 s → **115 ms** | 0 of 3 → **0 of 10** |
| `draft` | 12.5 s → **47 ms** | 16.9 s → **80 ms** | 0 of 3 → **0 of 10** |
| `draft` without an answer | 12.5 s → **11.6 s** | 17.0 s → **11.8 s** | 0 of 3 → **0 of 10** |
| `pursue` | 44.5 s → **18.3 s** | 33.3 s → **18.2 s** | 3 of 3 → **0 of 10** |
| `pursue` without an answer | 33.4 s → **18.8 s** | 37.1 s → **18.6 s** | 1 of 3 → **0 of 10** |

Alone, `withdraw` takes 4.9 s → **31 ms**. Every command sees one state of the journal, so a writer waits until the command is through. After 30 seconds it answers `world_busy` and has changed nothing. Before commands had one state, `withdraw` waited 0.3 s beside `draft` without an answer and 0.1 s beside `pursue` ([times](results/waiting-before.json)). **This wait is the price of one state,** and it stays until those commands use the index too.

## Three hard cases

**Records of an unknown form,** among 10,000 others:

| Such records | One question | `confirm` one relation | Reads everything |
|---:|---:|---:|---|
| 0 | 51 ms | 28 ms | no |
| 1 | 49 ms | 30 ms | no |
| 10 | 63 ms | 36 ms | no |
| 100 | 150 ms | 80 ms | no |
| 101 | 30.6 s | 5.2 s | yes |

Without the index one question among 10,000 records takes as long as the last row, whatever the records look like.

**One chain of 1,200 records, each made from the one before:**

| Median | Without | With |
|---|---:|---:|
| Store one more on top | 14 ms | 263 ms |
| Take back 1 of them, each | 282 ms | 569 ms |
| Store one more after 1 were taken back | 320 ms | 619 ms |
| Take back 10 of them, each | 237 ms | 578 ms |
| Store one more after 10 were taken back | 339 ms | 669 ms |
| Take back 100 of them, each | 253 ms | 576 ms |
| Store one more after 100 were taken back | 358 ms | 616 ms |
| One question at the lower end, after all of this | 7.9 s | 8.7 s |

**Here the index costs time.** The chain is the whole journal, so nothing can be left out, and choosing the slice comes on top. A record that is stored on top of a chain reads the whole chain first, which the version without the index does not do. The state after every group of withdrawals and the answers are the same.

**The hint of `ask`.** Eight sources wait and no set of them leads to an answer, so all 255 sets are tried:

| Records | One question | Copies | Runs |
|---:|---:|---:|---:|
| 10,000 | 8.2 s | 255 | 3 |
| 100,000 | 8.8 s | 255 | 1 |

The time does not grow with the journal, because every set is tried on a small copy. I therefore did not add another limit.

## How it works

The index only chooses which records are read. For every record it stores what the record is about: name, person, story, pair of relations, origin and content. A request opens a slice with the records it names and everything that decides about them. The code that decides did not change its rules and reads the slice instead of the journal.

- **It holds no answer and no state,** so there is nothing in it that could become wrong after a withdrawal.
- **It is written in the same transaction as the record.** After a write by older code without the index, the numbers of the last write differ. A reader then reads everything, and the next write builds the index again.
- **Deleting the `ix_*` tables, or one of them, loses nothing.** Commands then read everything, and the next write builds the same index.
- **A command that only reads writes nothing.** On a journal without an index it reads everything, as before.
- **A record of a form that the index does not know is read with every request of its scope.** What is well formed in it is filed as usual. Above 100 such records a request reads the whole journal and says so in `read_everything`. The ones that the owner has withdrawn do not count.
- **A record made from another one is read together with it,** in both directions and over any number of steps, and so are records that say the same.
- **`ask` still says when a longer path exists.** The slice holds the paths of up to four links and one longer path, if there is one among at most 5,000 relations. If that does not settle it, `search_limit` says `"determined": false`. **Here the index knows less than the whole journal does:** without it the same question is settled.
- Journals of up to 64 records are read whole, because it is faster.

## How equality was tested

[test_world_index.py](../../../tests/integration/test_world_index.py) runs the same random steps in two files, one with and one without the index. After every step it compares the result, two questions with `ask` and `draft`, the whole state, and the index with one that is built again. The steps are readings, `confirm`, `teach`, `challenge`, `withdraw`, `release`, `pursue`, `share`, `receive`, and records and withdrawals of participants.

- **24 histories of 45 steps, 1,080 steps: no difference.** It was repeated twice with 24 new histories, after the merge with #78 and on e25f2d6. Those also contain long chains, records made from others and records of an unknown form. The tests run 2 histories of 20 steps.
- **An earlier run found a real fault.** A teaching that arrived while its origin was on hold was not found by `release`, so its rule did not come back. It is fixed and has a test. The first 24 histories ran after the fix and include the one that found it.
- A write that is interrupted at any point leaves the journal as it was, also when it builds the index.
- Six deliberate faults in the index are all noticed.

## Limits

- **Writing on a long chain of records made from each other is slower than before,** see above.
- **A source that very many rules rest on is still slow to withdraw.** That is [T46](../../../docs/TASKS.md) and was not measured here. Withdrawing a whole package is such a case.
- **The hint of `ask` can take long.** Its time depends on the number of sources on hold that could help, up to 8, and hardly on the size of the journal.
- The lists of withdrawals are read whole, so the time grows with their number.
- **A row that somebody changes or deletes by hand is not noticed,** in the journal without a new number for the last write, or in the index. With missing index rows an answer can be wrong without a word. Counting the rows at every start would notice it, but takes about 65 ms with 100,000 records, nearly as long as the question itself, and grows with the journal. If in doubt, delete the `ix_*` tables.
- **Do not compare with the 16 ms for repeated questions in Parallel-01.** Those used kept answers, which this index leaves out.
- The journals are invented and regular: small families, eight rules, few sources per rule. Real ones can be less even.
- One computer: Windows, Python 3.13, 4 processors. Starting Python is not included. Times from another computer cannot be compared.

## Repeat it

```sh
python -B research/benchmarks/world-index-1/measure.py --records 100000 --index yes --out OUT.json
python -B research/benchmarks/world-index-1/reviews.py --out OUT.json
python -B research/benchmarks/world-index-1/limits.py --case odd --out OUT.json
NOVOX_INDEX_SEEDS=30 python -B -m unittest discover -s tests/integration -p test_world_index.py
```

The seeds, sizes and numbers of runs were committed before the first run. Every single time is in [results](results/).
