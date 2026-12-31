# world-index-1: one request no longer reads the whole journal

[Index](../../../core/orchestration/index.py) · [World journal](../../../core/orchestration/world.py) · [Task board](../../../docs/TASKS.md) · [Parallel-01, the study before it](../../records/parallel-01/README.md)

**Result.** With 100,000 records one question takes 79 ms instead of 315.6 s. The time no longer grows with the size of the journal. The answers are the same with and without the index in every compared case.

**Four commands are still as slow as before:** `draft` for a question without an answer, `pursue`, `install` and `receive` read the whole journal.

## Times

This table, the file sizes and the two cases from reviews were measured on commit 9d699de, before the merge with #78. The three hard cases were measured on b1b69ca, after it. Everything is measured again once #78 is in `main`.

Median of one operation, without → **with** the index:

| Median | 1,113 records | 10,111 records | 100,109 records |
|---|---:|---:|---:|
| One question (`ask`) | 1.1 s → **79 ms** | 21.2 s → **107 ms** | 315.6 s → **79 ms** |
| `confirm` one relation | 321 ms → **51 ms** | 4.5 s → **53 ms** | 56.7 s → **48 ms** |
| Store one record | 10 ms → **16 ms** | 12 ms → **17 ms** | 11 ms → **15 ms** |
| `withdraw` one relation | 202 ms → **49 ms** | 2.7 s → **49 ms** | 38.8 s → **44 ms** |
| Store one record, after the owner withdrew a source | 24 ms → **17 ms** | 154 ms → **17 ms** | 4.4 s → **14 ms** |
| Store one record, after a participant took a source back | 117 ms → **17 ms** | 956 ms → **18 ms** | 17.5 s → **15 ms** |
| One question, after both withdrawals | 5.6 s → **211 ms** | 64.7 s → **226 ms** | 878.3 s → **171 ms** |

| 95 % within, with the index | 1,113 | 10,111 | 100,109 |
|---|---:|---:|---:|
| One question (`ask`) | 108 ms | 135 ms | 90 ms |
| `confirm` one relation | 1.6 s | 1.9 s | 1.5 s |
| Store one record | 26 ms | 51 ms | 17 ms |
| `withdraw` one relation | 74 ms | 66 ms | 59 ms |
| Store one record, after the owner withdrew a source | 21 ms | 22 ms | 17 ms |
| Store one record, after a participant took a source back | 20 ms | 22 ms | 19 ms |
| One question, after both withdrawals | 249 ms | 303 ms | 195 ms |

- The first `confirm` of each run takes 1.4 to 1.9 s, because Python loads more modules for it. That run is the 95 % value of this row.
- **Storing one plain record got slower at every size,** by about 5 ms, because the index is written too.
- **The version without the index is a smaller sample.** An operation stops after 60 s, but not before 3 runs: at 100,000 records 3 to 20 runs per operation, at 10,000 records 3 to 20. With the index there are always 20.
- A first run of the version without the index was disturbed by other work. It was repeated and is not used here.

## File size and the first write

| Records | File before | File after | Building the index, once |
|---:|---:|---:|---:|
| 1,113 | 1.5 MB | 1.8 MB | 0.16 s |
| 10,111 | 13.0 MB | 15.5 MB | 1.65 s |
| 100,109 | 128.2 MB | 153.1 MB | 16.44 s |

The first write builds the index in one transaction. The file grows by about a fifth. I had expected twice the size.

## Two cases from reviews

A participant took one source back and then stores more sources, each with one relation:

| Records stored after the takeback | All, without → with | One of the last 50, without → with |
|---:|---:|---:|
| 300 | 7.0 s → **4.1 s** | 35 ms → **13 ms** |
| 600 | 25.3 s → **8.8 s** | 65 ms → **15 ms** |
| 1,200 | 88.4 s → **20.2 s** | 133 ms → **14 ms** |

One person has many children, each with a child, and every relation is stored in both directions:

| Children | Records | Question with an answer, without → with | Question without one, without → with |
|---:|---:|---:|---:|
| 100 | 1,320 | 2.0 s → **271 ms** | 1.1 s → **198 ms** |
| 200 | 2,620 | 5.2 s → **309 ms** | 2.8 s → **321 ms** |
| 400 | 5,220 | 8.6 s → **503 ms** | 4.9 s → **447 ms** |

With the index the time still grows here, because the question passes through the person with many relatives, and their relations are read.

The journals and answers of both ways were compared in both cases and are equal.

## Three hard cases

**Records of an unknown form,** among 10,000 others:

| Such records | One question | `confirm` one relation | Reads everything |
|---:|---:|---:|---|
| 0 | 97 ms | 60 ms | no |
| 1 | 107 ms | 77 ms | no |
| 10 | 138 ms | 84 ms | no |
| 100 | 330 ms | 293 ms | no |
| 101 | 20.2 s | 4.0 s | yes |

Without the index one question among 10,000 records takes as long as the last row, whatever the records look like.

**One chain of 1,200 records, each made from the one before:**

| Median | Without | With |
|---|---:|---:|
| Store one more on top | 12 ms | 262 ms |
| Take back 1 of them, each | 279 ms | 525 ms |
| Store one more after 1 were taken back | 307 ms | 585 ms |
| Take back 10 of them, each | 256 ms | 635 ms |
| Store one more after 10 were taken back | 347 ms | 676 ms |
| Take back 100 of them, each | 246 ms | 518 ms |
| Store one more after 100 were taken back | 342 ms | 545 ms |
| One question at the lower end, after all of this | 20.8 s | 16.9 s |

**Here the index costs time.** The chain is the whole journal, so nothing can be left out, and choosing the slice comes on top. A record that is stored on top of a chain reads the whole chain first, which the version without the index does not do. The state after every group of withdrawals and the answers are the same.

**The hint of `ask`.** Eight sources wait and no set of them leads to an answer, so all 255 sets are tried:

| Records | One question | Copies | Runs |
|---:|---:|---:|---:|
| 10,000 | 6.3 s | 256 | 3 |
| 100,000 | 4.2 s | 256 | 1 |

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

- **24 histories of 45 steps, 1,080 steps: no difference.** After the merge with #78 this was repeated with 24 new histories, which also contain long chains, records made from others and records of an unknown form. The tests run 2 histories of 20 steps.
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
