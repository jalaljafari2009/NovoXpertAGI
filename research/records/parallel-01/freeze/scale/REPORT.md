# Scale 01: can the evidence store grow from 1,000 to 100,000 direct records?

**Answer.** With the scoped index (arm C), yes for ordinary changes and questions, with decisions equal to an independent replay in every compared case. No for a change to a source that most rules lean on: that takes about 8 s, at most 14 s, at 100,000 records and holds the write lock meanwhile. The native store (arm B) decides the same, but one question costs about 26 s at 100,000.

**Added after the freeze, no verdict changed.** (1) End to end with the native reader: B and C equal in all 24 items per rung. OPTIMIZED was requested and REFERENCE ran all 144 times. All answers of that step were "missing", KINTYPE it shows time and storage, not composed answers. (2) SUPPLEMENTARY step 1b, designed after (1) was seen: with taught rules 16 of 24 items were answered at each rung, B and C equal in every request, and both dropped the 3 answers of a withdrawn rule and kept the other 13. Withdrawing only the check behind the rule dropped none, a product defect. (3) EXPLORATORY, POST HOC hub test: with durable marks the hub change commits in 89 ms instead of 8,670 ms at the median at 100,000, with equal answers, but change and catch-up together take 2.0 times as long as before.

This is storage scaling, not learning. Of 107,222 links at 100,000 records, 87,641 are marked generated. The 64 distinct rules are the same at all rungs. Up to 10,000 every story has its own shape; at 100,000, 3,909 of 4,900 stories reuse one. KINTYPE the 100,000 rung is synthetic scaling.

Arms: A, independent replay in memory, imports no project code. B, unchanged native store. C, the same store file with a reverse dependency index (`src/core/orchestration/index.py`). Source commit bfa2da7e2b17604106d44aeef4b4c5d11f421743. `PLAN.json` was frozen before the measured seeds were generated; the code hashes are in it.

## Verdict per gate

| Gate | Verdict |
|---|---|
| Exact equality with A, primary | pass. 9 orders, 2,700 changes and 720 probes, no difference in what was compared |
| Planted faults are caught | pass. 8 of 8 in the harness, 5 of 5 in the index tests |
| Speed, memory and hub targets | pass, all five, see below |
| Independent recount equals the summary | pass, no problems (`recount.json`) |
| Growth without slowing **every** request | not met for hub updates of C. They had no frozen limit, KINTYPE this is a finding, not a gate result |
| End to end with the native reader | run after the freeze, 24 matched questions per rung, B and C equal in all. Section of its own below. It does not change the verdicts above |
| 1,000,000 records | not run, forecast only |

At 100,000 B was compared on a sample: about 245 of about 940 answers after changes, and about 131 of 612 full scope states per order. C was compared in full. This reduction was frozen in the plan.

### Frozen targets

| Target at 100,000 | Limit | Pooled | Each order | Verdict |
|---|---|---|---|---|
| local update of C, p95 ms | 250 | 138 | 110, 106, 183 | pass |
| warm lookup of C, p95 ms | 50 | 16 | 18, 23, 0.97 | pass |
| process tree, MiB | 2048 | 763 | 761, 763, 745 | pass |
| local update p95 of C, 100,000 against 1,000 | 4x | 1.65x |  | pass |
| hub changes at least 10 % of the questions, all rungs | 10 % | 25.3 %, 17.3 %, 17.1 % (least) |  | pass |

### Latency, all orders together: p50 / p95 / p99 in ms (samples)

| Operation | Arm | 1,000 | 10,000 | 100,000 |
|---|---|---|---|---|
| update local | B | 19 / 53 / 119 (813) | 20 / 195 / 264 (813) | 21 / 2,306 / 2,586 (813) |
| update local | C | 34 / 84 / 168 (813) | 35 / 88 / 146 (813) | 41 / 138 / 293 (813) |
| update hub | B | 19 / 39 / 249 (57) | 68 / 248 / 285 (57) | 32 / 2,238 / 3,717 (57) |
| update hub | C | 156 / 264 / 1,037 (57) | 656 / 1,056 / 1,368 (57) | 8,136 / 13,899 / 14,006 (57) |
| update shared rule | B | 19 / 29 / 31 (30) | 183 / 257 / 273 (30) | 1,999 / 2,447 / 2,461 (30) |
| update shared rule | C | 31 / 66 / 110 (30) | 42 / 212 / 229 (30) | 44 / 103 / 147 (30) |
| first answer | B | 182 / 323 / 434 (900) | 1,737 / 2,701 / 3,678 (900) | 27,018 / 40,476 / 58,365 (225) |
| first answer | C | 0.41 / 0.92 / 1.68 (900) | 0.46 / 1.08 / 1.79 (900) | 0.53 / 1.17 / 2.45 (900) |
| lookup | B | 190 / 298 / 364 (1000) | 1,700 / 2,386 / 2,730 (1000) | 26,133 / 31,491 / 32,878 (120) |
| lookup | C | 0.48 / 1.10 / 1.67 (1000) | 0.61 / 1.83 / 3.45 (1000) | 0.94 / 16 / 48 (1000) |
| fresh | B | 200 / 324 / 404 (288) | 1,627 / 2,408 / 2,895 (288) | 14,515 / 32,391 / 35,746 (72) |
| fresh | C | 1.65 / 4.50 / 6.29 (288) | 3.10 / 36 / 57 (288) | 19 / 113 / 182 (288) |
| cold open and first answer | B | 211 / 333 / 333 (15) | 1,451 / 2,473 / 2,473 (15) | 24,441 / 39,435 / 39,435 (15) |
| cold open and first answer | C | 3.37 / 4.48 / 4.48 (15) | 3.48 / 42 / 42 (15) | 4.56 / 7.58 / 7.58 (15) |
| lookup, answer derived again | C | 1.50 / 3.90 / 6.58 (1000) | 2.26 / 20 / 66 (1000) | 11 / 171 / 341 (1000) |

### Each order on its own: p50 / p95 / p99 in ms

| Order | Least free memory MB | Pressure alarms | Host load p50 / p95 | C local update | C lookup | C hub | B local update | B lookup |
|---|---|---|---|---|---|---|---|---|
| 1000-1 | 10,839 | 0 | 0.21 / 0.39 | 34 / 83 / 645 | 0.50 / 1.12 / 2.37 | 136 / 682 / 682 | 20 / 61 / 325 | 207 / 326 / 371 |
| 1000-2 | 10,849 | 0 | 0.23 / 0.42 | 33 / 84 / 340 | 0.42 / 0.90 / 1.67 | 136 / 264 / 264 | 18 / 45 / 81 | 186 / 267 / 334 |
| 1000-3 | 11,174 | 0 | 0.20 / 0.36 | 39 / 88 / 114 | 0.55 / 1.10 / 1.42 | 173 / 1,037 / 1,037 | 19 / 55 / 135 | 189 / 259 / 322 |
| 10000-1 | 10,026 | 0 | 0.24 / 0.37 | 32 / 74 / 102 | 0.57 / 1.25 / 1.80 | 615 / 1,368 / 1,368 | 19 / 190 / 285 | 1,648 / 2,266 / 2,485 |
| 10000-2 | 6,838 | 0 | 0.22 / 0.35 | 34 / 88 / 130 | 0.61 / 1.31 / 2.68 | 710 / 836 / 836 | 21 / 212 / 265 | 1,715 / 2,391 / 2,655 |
| 10000-3 | 4,075 | 1 | 0.23 / 0.37 | 41 / 100 / 186 | 0.71 / 2.47 / 15 | 656 / 1,125 / 1,125 | 22 / 195 / 259 | 1,729 / 2,433 / 3,162 |
| 100000-1 | 3,880 | 2 | 0.24 / 0.44 | 41 / 110 / 293 | 2.22 / 18 / 48 | 7,597 / 14,006 / 14,006 | 21 / 2,198 / 2,613 | 26,863 / 30,766 / 31,299 |
| 100000-2 | 4,360 | 0 | 0.16 / 1.00 | 43 / 106 / 158 | 0.92 / 23 / 61 | 8,136 / 13,942 / 13,942 | 23 / 2,369 / 2,586 | 17,741 / 32,696 / 33,000 |
| 100000-3 | 1,485 | 4 | 0.23 / 1.00 | 40 / 183 / 341 | 0.45 / 0.97 / 1.34 | 8,311 / 13,335 / 13,335 | 19 / 2,290 / 2,776 | 26,151 / 30,144 / 32,878 |

### Work, memory and disk

| Measure | 1,000 | 10,000 | 100,000 |
|---|---|---|---|
| processor s per lookup, B / C | 0.199 / 0.0005 | 1.6703 / 0.0005 | 22.0151 / 0.0008 |
| processor s per local update, B / C | 0.0085 / 0.0157 | 0.0318 / 0.0148 | 0.3255 / 0.0178 |
| processor s per hub update, B / C | 0.0082 / 0.1335 | 0.0817 / 0.5929 | 0.9134 / 8.8947 |
| rows read per question, B / C kept / C derived | 11,563 / 3.00 / 14 | 78,708 / 3.00 / 15 | 770,792 / 3.00 / 19 |
| rows read per local update, B / C | 32 / 100 | 13 / 67 | 9.10 / 57 |
| rows read per hub update, C | 1,730 | 6,904 | 60,308 |
| questions rechecked per local update, share | 1.018 % | 0.086 % | 0.008 % |
| bytes written per byte delivered, B / C, hubs included | 83.2 / 268.2 | 81.5 / 440.6 | 82.8 / 4,716.4 |
| largest rollback journal MB, B / C | 0.06 / 0.29 | 0.06 / 1.03 | 0.06 / 9.09 |
| write-ahead log bytes | 0 | 0 | 0 |
| file at start MB, B / C | 1.5 / 2.9 | 14.6 / 27.5 | 144.4 / 273.1 |
| peak resident MiB, B / C / driver with A | 36 / 32 / 29 | 93 / 54 / 66 | 668 / 308 / 429 |
| first build s: native load / index / questions | 0.56 / 0.54 / 0.19 | 7.14 / 5.96 / 2.30 | 208 / 79 / 34 |
| index built anew s, median | 0.87 | 9.92 | 150 |
| whole cold process ms p50, B / C | 808 / 537 | 2,051 / 503 | 25,236 / 541 |

### What the rungs hold (order 1)

| Count | 1,000 | 10,000 | 100,000 |
|---|---|---|---|
| direct active | 1000 | 10000 | 100000 |
| records | 1155 | 11440 | 113967 |
| live records | 1109 | 11007 | 109511 |
| scopes | 1 | 6 | 51 |
| scope sizes | [1000] | [5000, 1000] | [50000, 1000] |
| link supports | 1045 | 10687 | 107222 |
| unique semantic claims | 942 | 9493 | 95304 |
| stories | 50 | 498 | 4900 |
| stories with a new shape | 50 | 498 | 991 |
| stories generated from a used shape | 0 | 0 | 3909 |
| links marked generated | 94 | 1042 | 87641 |
| lessons | 64 | 384 | 3264 |
| distinct rules | 64 | 64 | 64 |
| checks and books | 34 | 204 | 1734 |
| goals | 150 | 1494 | 14700 |
| goal status | {answered: 98, missing: 49, conflict: 3} | {answered: 1017, missing: 452, conflict: 25} | {answered: 9903, missing: 4571, conflict: 226} |

### Equality receipts

| Order | Deliveries | Answers after changes B / C | Full states B / C | Kept answers of C | Fresh | Lookups | Difference files | Rows sha256 |
|---|---|---|---|---|---|---|---|---|
| 1000-1 | 380 | 952 / 952 | 12 / 12 | 1,800 | 96 | 334 | 0 | f300c8192b3a9f20 |
| 1000-2 | 380 | 935 / 935 | 12 / 12 | 1,800 | 96 | 333 | 0 | 61c8e3ca71f59ae9 |
| 1000-3 | 380 | 933 / 933 | 12 / 12 | 1,800 | 96 | 333 | 0 | f28ba0af10b1c118 |
| 10000-1 | 380 | 933 / 933 | 72 / 72 | 17,928 | 96 | 334 | 0 | 1dcb853bb610f348 |
| 10000-2 | 380 | 936 / 936 | 72 / 72 | 17,928 | 96 | 333 | 0 | ed22048a2c8e00d7 |
| 10000-3 | 380 | 930 / 930 | 72 / 72 | 17,928 | 96 | 333 | 0 | 68ef52edfcfaf226 |
| 100000-1 | 380 | 242 / 940 | 131 / 612 | 176,400 | 96 | 334 | 0 | 19bc21028b7448b7 |
| 100000-2 | 380 | 252 / 943 | 130 / 612 | 176,400 | 96 | 333 | 0 | e7bec52cd3805fe6 |
| 100000-3 | 380 | 240 / 926 | 132 / 612 | 176,400 | 96 | 333 | 0 | 8e878ad276336410 |

Local writes of C above 250 ms: 23. In 16 of them the processor worked less than a third of the time, KINTYPE they waited.


## How to read the timings

- One heavy step ran at a time under the shared lock, but light steps of other lanes and other programs ran beside it. Host load is in the table; its p95 reached 1.00 in 100000-2 and 100000-3.
- Free memory fell to 1.5 GB in 100000-3, caused by other programs; our tree stayed at 745 MiB. That order has the highest local p95 of C (183 ms against 110 and 106). Several of its slow writes used almost no processor time, which fits waiting for the disk, but the cause was not isolated. Its lookups were the fastest of the three. Nothing was rerun or dropped.
- "Cold" means a new process. The file cache of the system was warm.
- The process tree of the target table is the sampled peak of the shared lock monitor (private bytes). The sum of the separate peaks of the processes, which is an upper bound, is 1,404 MiB at 100,000.
- The shared lock monitor reports a process tree of 9,163 MB for the exploratory 10,000 run and paused other lanes for a moment. The two arms used about 30 MiB each and free memory did not fall. The likely cause is a foreign process whose recorded parent number now belongs to one of ours. Not proven.
- p99 of small samples (hub, shared rule, cold) is nearly the maximum.

## Costs of the index

- An ordinary write is slower than native: 41 ms against 21 ms at the median. The gain is in the question after it.
- The file is 1.9 times as large. Building the index anew took 150 s at 100,000 (measured at the end of an order, with all kept questions).
- C writes 4,716 bytes per delivered byte at 100,000 with hub changes included, B 83.

## What limits growth

1. **C: hub update.** Every dependent question is derived again in one write transaction: about 17 % of 14,700 questions changed, 60,308 rows read, 8.9 s of processor time. It grew 12 times from 10,000 to 100,000. Committing at once with marks on the dependent answers was tried afterwards, see the exploratory section.
2. **B: `World.project`.** Each question reads every record of the owner several times: 770,792 rows and 22 s of processor time at 100,000.
3. C still reads the waiting records and revoked roots of a scope as a list on each evidence write.
4. The commands `confirm`, `teach` and `withdraw` by name still search with `project`, KINTYPE they stay as slow as B. Code-admission scopes also run natively, and a write by a native program forces a full index build. All are counted in the statistics of the index.

## Forecast for 1,000,000, not measured

Extrapolated from the last two rungs, with one scope of half the records: B 4 to 7 minutes per question and 5 to 7 GB of memory. C: hub update 80 to 150 s, index build 25 to 40 minutes, file about 2.7 GB, local update median 45 to 80 ms. The memory of C and its p95 are uncertain, because the file would no longer fit the cache. Two ratios are a weak basis; treat these as orders of magnitude.

## Differences and findings

- First differences in measured rows: none. The planted ones are in `fault-tests.json`.
- `World.withdraw` and `World.revoke_root` check no authority. Neither method takes a caller, KINTYPE neither can refuse one. `harness/repro_authority.py` is a minimal reproduction in memory: two sources of two holders are removed by a caller that holds neither. The command line records the name given with `--by` and says that it is not verified. The adapter of this study adds a check; the product does not have it. Not fixed here.
- A lesson that is delivered again after its check was withdrawn waits as unresolved instead of being recognised as a duplicate. Native behaviour, equal in all arms.
- Corrections, including those after the freeze, are in `CORRECTIONS.md`.

## End to end with the native reader

Run after the freeze with the go-ahead of the coordinator. Each of 24 stories goes through the command line route `read` unchanged: reader process, storing, answer. B and C each work on a copy of the store of order 1. Items: 24 of the opened development panel of Seed Brain, evenly by length from 221 to 1,099 characters, the same at every rung (`items_sha256` in the rows). One slot per rung.

| Rung | Arm | Reader s, p50 / p95 | Store and command s, p50 / p95 | Total s, p50 / p95 | Reader calls | Refusals | Fallbacks | Truncated | Links stored | B equals C | Whole scope equal |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1,000 | B | 9.48 / 11.20 | 0.60 / 0.83 | 10.24 / 11.95 | 24 | 0 | 0 | 0 | 321 | 24 of 24 | yes |
| 1,000 | C | 9.67 / 12.47 | 0.40 / 0.73 | 10.13 / 12.85 | 24 | 0 | 0 | 0 | 321 | 24 of 24 | yes |
| 10,000 | B | 9.23 / 10.84 | 3.06 / 3.79 | 12.30 / 14.12 | 24 | 0 | 0 | 0 | 321 | 24 of 24 | yes |
| 10,000 | C | 9.35 / 10.27 | 0.36 / 0.68 | 9.74 / 10.97 | 24 | 0 | 0 | 0 | 321 | 24 of 24 | yes |
| 100,000 | B | 8.85 / 11.52 | 33.25 / 35.80 | 42.30 / 45.14 | 24 | 0 | 0 | 0 | 321 | 24 of 24 | yes |
| 100,000 | C | 8.80 / 9.96 | 0.34 / 0.64 | 9.14 / 11.00 | 24 | 0 | 0 | 0 | 321 | 24 of 24 | yes |

Script sha256 fd6a9340163329896a26311d3bc1f41fc415b2fa3b76214fbea0ecf9cc5e4530. Rows sha256: 1,000 41a311bb1b252e80, 10,000 ba5951618066dd77, 100,000 80e5177f93f550cc.

- 144 reader processes, one per item and arm. No refusal, error or truncation. The largest process tree was 1,024 MB.
- The profile OPTIMIZED was requested and REFERENCE was used every time, reason `no_closure_on_nt3_path`. The reader reports this as its normal route, not as a fallback. KINTYPE no gain from the optimized profile is claimed.
- **Limit of this comparison: every answer and every proposal is "missing", in both arms.** The rules in the generated stores use coded relation names, and the reader uses plain ones, KINTYPE no rule can join its links. Equality here covers the reading, the stored records and the whole scope afterwards. It says nothing about composed answers. Those were compared in the measured rungs only.
- With C the store is a small part of a request; the reader, about 9 s with its start, is what remains. With B at 100,000 the store takes longer than the reader.
- Script: `harness/e2e_reader.py`, tests with a stub reader in `harness/test_e2e.py`, rows in `runs/e2e/`, summary in `e2e-summary.json`. Two development runs of 2 items came first. The second repeats the first after profile fields were added to the rows.

## Step 1b: composed answers end to end (SUPPLEMENTARY, designed after step 1 was seen)

Same 24 items, order and stores. First the rules that the stories need are taught with the command `teach`, under the plain relation names of the reader, with the declared origin "synthetic origin: public rule table of the story generator". The 16 type rules of that table give 36 rules over relation names that some chain of at most four read links looks up. They were chosen from an earlier reading of the opened development panel by the same checkpoint, without opening an answer (`harness/e2e_rules.py`). Per item: `read`, then `confirm` for the links that the proposal cites, then `ask` within the story. Without a confirmation the product never answers from a reading. Declared in the script before the run: 16 of 24 answerable, 13 after the withdrawal; fewer than 8 would have been "not exercised".

| Count or time | 1,000 | 10,000 | 100,000 (beside one heavy and one light step) |
|---|---|---|---|
| rules taught / records added by that, B and C | 36 / 72 and 72 | 36 / 72 and 72 | 36 / 72 and 72 |
| links confirmed / records added in all, B and C | 60 / 454 and 454 | 60 / 454 and 454 | 60 / 454 and 454 |
| requests to both arms / unequal | 173 / 0 | 173 / 0 | 173 / 0 |
| whole scope equal at the end | yes | yes | yes |
| answered of 24 / as arm A expects | 16 / 24 of 24 | 16 / 24 of 24 | 16 / 24 of 24 |
| answered with at least one rule | 16 | 16 | 16 |
| answered and right | 16 of 16 | 16 of 16 | 16 of 16 |
| answers resting on the withdrawn rule | 3 | 3 | 3 |
| still answered after its check was withdrawn | 3 | 3 | 3 |
| dropped after the rule was withdrawn / others kept | 3 / 13 | 3 / 13 | 3 / 13 |
| reader calls / refusals / fallbacks / truncated | 48 / 0 / 0 / 0 | 48 / 0 / 0 / 0 | 48 / 0 / 0 / 0 |
| profile that ran | REFERENCE | REFERENCE | REFERENCE |
| teach s, p50 / p95, B ; C | 0.20 / 0.38 ; 0.22 / 0.79 | 1.39 / 1.75 ; 1.94 / 2.50 | 18.54 / 28.53 ; 23.32 / 36.20 |
| confirm s, p50 / p95, B ; C | 0.13 / 0.22 ; 0.16 / 0.21 | 0.82 / 1.09 ; 0.98 / 1.32 | 10.04 / 15.03 ; 12.47 / 18.37 |
| ask s, p50 / p95, B ; C | 0.27 / 0.34 ; 0.01 / 0.01 | 2.07 / 2.64 ; 0.01 / 0.01 | 30.65 / 42.12 ; 0.01 / 0.05 |
| reader s, p50 / p95, B ; C | 8.97 / 10.57 ; 9.56 / 10.42 | 8.44 / 9.68 ; 8.79 / 10.00 | 9.69 / 13.14 ; 10.37 / 17.18 |
| store part of read s, p50 / p95, B ; C | 0.61 / 0.92 ; 0.34 / 0.65 | 3.06 / 3.52 ; 0.40 / 0.70 | 39.38 / 55.40 ; 0.57 / 1.42 |

Script sha256 37a1551e6d8d37e55e2f8f4df148c2685fd3c12db95699995a91ce716422d9e2. Rows sha256: 1,000 d0d623610c00f73c, 10,000 a048161e490ceedb, 100,000 7ebd33a7c96f6fdd.

- **The withdrawal shows a product defect.** Withdrawing the check behind a taught rule (`World.withdraw` on the record of the teacher) leaves the rule and all answers that rest on it, in B and in C alike, because `teach` stores no evidence root (`learn_rule` uses `admit`, not `admit_evidence`). Only the command `withdraw --rule` removes the rule. After that B and C both drop the answers that rested on it and keep the others. The bound rules of the frozen workload do fall with their checks. This matches the known open point about `confirm` and `teach`; it is not fixed here.
- **Timings of the 100,000 rung of step 1b are "beside one heavy and one light step".** The run began at 11:51 on 29 December. From 11:55 a second light step could run beside it, and from 12:41 another heavy step as well. The rows carry no clock time, KINTYPE the label holds for the whole rung. Do not compare these times with the other rungs. All other timings in this report are from before 11:55. Equality is not affected.
- `teach` and `confirm` search with the native projection in both arms, KINTYPE C is not faster there.
- "Right" is a count against the answers of the generator, opened by the summary only. It is not an accuracy study: the rules come from the same table as the answers, and the links were confirmed without a look at the text.

## Hub change with deferred answers (EXPLORATORY, POST HOC)

A subclass in `explore/deferred.py`. `index.py`, the frozen harness and `scale-01.patch` are unchanged. A change that reaches more than 25 watched questions commits at once and writes one durable mark per question in the same transaction. A marked answer is never served: a question derives it from the current records, and small resumable steps of 50 derive the rest. The file carries its freshness under another name, KINTYPE a program with the plain index rebuilds before it answers. Developed on the seed defer-dev-1, then frozen (`explore/PLAN.json`), then one new seed with one order per rung. B was not run.

**Equality with arm A: no difference at any rung.** At 100,000, 713,664 answers were compared, 646,251 of them while marks were open: before any catch-up, in the middle, after crashes before and behind the commit and inside a step, after restarts, and with changes and withdrawals arriving in between.

| Measure | 1,000 | 10,000 | 100,000 |
|---|---|---|---|
| deferred changes, hub / other | 19 / 0 | 19 / 3 | 19 / 0 |
| C: commit | 137.8 / 307.2 | 712.0 / 1,182.1 | 8,669.9 / 15,011.0 |
| D: commit | 39.4 / 62.2 | 42.3 / 60.5 | 88.5 / 174.7 |
| C: write lock | 136.4 / 305.7 | 707.9 / 1,179.1 | 8,651.2 / 14,988.7 |
| D: write lock at the change | 38.9 / 61.7 | 41.8 / 59.6 | 87.5 / 173.8 |
| C: first question after | 0.3 / 1.0 | 0.4 / 0.9 | 0.8 / 2.5 |
| D: first question after, a marked answer | 1.9 / 3.9 | 2.7 / 8.9 | 3.2 / 11.1 |
| D: whole catch-up | 123.5 / 249.9 | 899.0 / 1,350.6 | 19,531.3 / 25,187.7 |
| D: longest lock of one step | 117.4 / 224.8 | 215.8 / 382.1 | 736.5 / 1,358.5 |
| D: commit and catch-up together | 167.3 / 298.4 | 945.4 / 1,403.9 | 19,579.2 / 25,276.2 |
| wall time of all, C / D with catch-up, s | 3.0 / 3.6 | 15.2 / 20.8 | 191.6 / 391.5 |
| processor s, C / D commit / D catch-up | 2.2 / 0.4 / 2.2 | 13.4 / 0.5 / 13.0 | 179.2 / 1.0 / 195.3 |
| rows read, C / D commit / D catch-up | 32,137 / 10,690 / 22,401 | 135,654 / 19,160 / 122,041 | 1,142,461 / 104,191 / 1,089,854 |
| MB written, C / D commit / D catch-up | 9.3 / 2.7 / 7.6 | 38.1 / 3.1 / 71.2 | 768.5 / 3.4 / 1,716.8 |
| other changes p50 / p95, C ; D | 34 / 84 ; 33 / 79 | 34 / 79 ; 35 / 71 | 41 / 91 ; 43 / 85 |
| host load p50 / p95 | 0.30 / 0.50 | 0.25 / 0.41 | 0.22 / 0.43 |
| checked run: answers compared, after a crash before the commit | 900 | 4,590 | 44,802 |
| checked run: answers compared, after the index was built anew | 150 | 765 | 7,467 |
| checked run: answers compared, after the last restart | 150 | 1,494 | 14,700 |
| checked run: answers compared, before any catch-up | 2,850 | 14,535 | 141,873 |
| checked run: answers compared, in the middle of the catch-up | 2,850 | 14,535 | 141,873 |
| checked run: answers compared, with changes during the catch-up | 7,650 | 43,620 | 362,949 |
| checked run: compared while marks were open | 13,350 | 74,985 | 646,251 |
| checked run: changes arriving during a catch-up | 152 | 152 | 140 |
| checked run: difference files | 0 | 0 | 0 |


Times are p50 / p95 in ms over the deferred changes, the largest value where fewer than 20. Work is the sum over them.

- Finding the dependents is cheap: 11 ms at the median at 100,000, writing 2,556 to 2,560 marks 10 ms.
- **The work is moved, not saved.** At 100,000 change and catch-up together took 2.0 times the wall time of the frozen index, 1.1 times its processor time and 2.2 times its written bytes. The processor time is nearly the same, KINTYPE the extra time is mostly waiting; the likely cause is that each of the 988 steps commits on its own.
- No lock is long any more, but a step of 50 answers still holds it for up to 1.4 s at 100,000. A smaller step would shorten that and add commits. Not tried: one design round only.
- What is lost: at commit the store knows which answers **may** have changed, not which did. A user of the list of changed questions gets it only as the catch-up proceeds.
- A question on a marked answer pays the derivation each time until the catch-up reaches it.
- Planted faults, all caught (`explore/fault-tests.json`): forgotten mark, mark ignored, mark written after the commit, mark cleared without derivation, mark dropped by a local change.

## For integration

`harness/adapter.py`:

- `Store(path, indexed, authority)`, `.apply(event)`, `.withdraw(origin, lineage, revision, by)`, `.query(scope, a, b)`, `.watch(scope, pairs)`, `.load(ops)`, `.digest(scope, native=False)`, `.changed`, `.close()`
- class method `Store.rebuild(path, events, authority, indexed=False)`

Event forms are in its docstring. Receipts for all three rungs are in the table above and, with workload hashes, in `orders.json`. Store files after the last change of order 1: `runs/measured/{1000-1,10000-1,100000-1}/{B,C}.sqlite3`. Builder: `harness/gen.py N ORDER SEED FOLDER`, deterministic, then `Store.rebuild`. Change to the source: `scale-01.patch`, one file changed and two new. **It is made against bfa2da7 and has to be ported to the current public main.** As a hint only: it also passes `git apply --check` on 009e83d, the newest main that was fetched on this host. Nothing was fetched for this check.

## Return

Left out of the return: `work/` (helper scripts and logs with local paths), `runs/dev`, `runs/devm`, `runs/e2e-dev`, `runs/e2e-test` and the development part of `runs/explore` (development runs, no reported figure comes from them), `runs/work` (generated inputs). The inputs can be made again: `harness/gen.py N ORDER measured-1 FOLDER`, and their sha256 are in each `runs/measured/*/done.json` under `ready.files`. The same holds for `runs/explore/work`: `gen.py N 1 defer-1 FOLDER`, sha256 in `runs/explore/<N>/*/done.json` under `files`.

## Run again

From this folder, with Python 3 and the standard library:

    python -B harness/gen.py 1000 1 measured-1 WORK
    python -B harness/run.py WORK OUT --keep
    python -B harness/test_harness.py WORK
    python -B harness/lane.py run
    python -B harness/lane.py summary
    python -B harness/recount.py runs/measured summary.json
    python -B harness/orders.py runs/measured runs/USAGE.jsonl ../HEAVY-LOG.jsonl orders.json
    python -B harness/report_tables.py .
    python -B harness/test_e2e.py runs/measured/1000-1 WORK2
    python -B harness/e2e_reader.py run PANEL runs/measured/1000-1 OUT.jsonl
    python -B harness/repro_authority.py
    python -B harness/e2e_rules.py e2e1b-rules.json
    python -B harness/test_composed.py runs/measured/1000-1 WORK3
    python -B harness/e2e_composed.py run PANEL runs/measured/1000-1 e2e1b-rules.json OUT.jsonl
    python -B explore/test_hub.py runs/explore/work/dev-1000
    python -B explore/lane_x.py run
    python -B explore/lane_x.py summary

`lane.py run` resumes and skips finished orders. It needs the shared lock module of the study. The tests are in `src/tests/integration/test_world_index.py`; run them from `src` with `python -B -m unittest tests.integration.test_world_index`.
