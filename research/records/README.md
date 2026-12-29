# Experiment records

These are the records of our own experiments from 23 to 29 December 2026: plans, code, results, mistakes and corrections. Failures and open results are kept next to gains.

**New here?** [What we learned](../FINDINGS.md) tells the whole story in plain English, by topic, with a link to the study behind each lesson.

**Read this first.** Every study here is an internal test on synthetic data, mostly with one reader seed. "Checker", "teacher" and "reply" mean a simulated source that knows the reference, unless a page says otherwise. A recount by a second agent is a check and not an independent replication. None of this shows general intelligence, a network between users, or a reader for real program code.

## Learning rules from checked answers

The brain studies use [ERGT](../../docs/specifications/reader-port.md) as a reader of short kinship stories. The graph holds what was read, asks questions, learns missing rules and takes them back.

| Study | Question | Verdict as recorded |
|---|---|---|
| [LEARN01](learn01/README.md) | Can the graph learn a missing rule from a checked answer? | Partial: 50 of 68, 75 % needed |
| [LEARN02](learn02/README.md) | Can elimination find the rule? Do edges matter? | Supported: 84 of 86. Edges better, p = 0.029, but one Transformer does as well |
| [LEARN02-B](learn02b/README.md) | Are the chosen questions more useful? | No, 5 of 8 rules. Transfer yes, 4 of 4 |
| [Brain 01.1](brain-01.1/README.md) | Does remembered experience in the geometry repair readings? | Utility gate failed, 0 repairs. Memory loop passes |
| [Brain 01.2T](brain-01.2T/README.md) | Ask where the decision depends on it? | Answer gain at graph cost, no promotion |
| [Brain 01.3](brain-01.3/README.md) | What should one fallible check buy? | Value of the probe unresolved. Reserve for later not supported |
| [Brain 01.4](brain-01.4/README.md) | One question, then new families after a restart? | Transfer shown on this panel. Safe correction not passed |
| [Brain 01.5](brain-01.5/README.md) | Withdraw by source. What if a rule contradicts an old answer? | Repaired in an isolated copy, not merged. Ask, else keep, on few stories |
| [Brain 01.6](brain-01.6/README.md) | Can one question stop a wrong lesson? | Supported by the registered rule, direction largely built in. Two other questions open |
| [Brain 01.7](brain-01.7/README.md) | Can half a wrong lesson be repaired? | Do not expand: two new wrong answers |
| [Brain 01.8](brain-01.8/README.md) | Reread the fact or repair the rule? | Inconclusive |
| [Brain 01.9](brain-01.9/README.md) | Does choosing the third question help? | No gain shown, and uninformative: a third question was allowed in 2 of 17 mixed histories. Deployment blocked |
| [Parallel-01](parallel-01/README.md): Seed Brain 01, Brain 01.10, Collective 01, Scale 01, integration | Is a planned pair of questions better? Do two checkers, shared lessons and 100,000 records work? | No gain shown for the pair. Two checkers: feasibility only, simulated. Equivalence of sharing not shown. Storage targets met except for hub changes. Deployment blocked |

## Before the brain studies: memory, reading and plumbing

Persistent geometry and Test 2 have their code and rows, the restored rule its totals. The rest are summaries.

| Study | Question | Verdict as recorded |
|---|---|---|
| [Kinship text and Test 2](kinship-reading/README.md) | Do edges help reading? Can a lesson cross domains? | Edges help on kinship text. Lessons found by structure cross domains, underpowered |
| [Persistent geometry](persistent-geometry/README.md) | Does memory inside the geometry change answers? | Geometry changed in 30 of 30 cases, no decision changed. Importing stored events did |
| [Reader in the application](reader-integration/README.md) | Does a real reader work inside the evidence graph? | Plumbing works. No learning shown by it |

## Engine

| Study | Question | Verdict as recorded |
|---|---|---|
| [Engine optimization](engine-optimization/README.md) | The same output in less time? | One method adopted: 34 to 41 % less model time on long inputs, outputs equal on 77 of 77 |
| [Earlier engine pilots](engine-optimization/EARLIER-PILOTS.md) | Less memory, reuse between requests? | Leads only. Reuse rejected |

## Reading program code

| Study | Verdict as recorded |
|---|---|
| [Sixteen earlier studies](code-readers/README.md): Seed, XR, branch readers and others | No usable code reader. Several failures to fit, and shortcuts found in our own test |

## How to check these records

- [PROVENANCE.md](PROVENANCE.md): where every file comes from, and what the hashes can and cannot prove about "plan first, result later".
- [CLOSED-PANELS.md](CLOSED-PANELS.md): finished test sets. **Never use them again as blind tests.**
- [DATA.md](DATA.md): the row files, which carry their own licence, with size and digest.
- `SOURCES.json`: the source, digest and edits of every copied file.
- `python -B research/records/check_public.py` looks for private content. With `--self-test` it first proves that it finds planted examples.

Things you can run now, offline, with Python 3.10 or later:

```sh
cd research/records/brain-01.1/kit11 && python -B run_checks.py
cd research/records/brain-01.4/kit4 && python -B test_bridge.py
cd research/records/code-readers/branch-reader-02 && python -B score2.py
cd research/records/persistent-geometry && python -B recount.py --check
cd research/records/kinship-reading && python -B recount.py --check
cd research/records/code-readers && python -B recount.py --check
cd research/records/code-readers && python -B rerun.py
```

The first two test the rules on synthetic fixtures. The third recomputes a study's result file from its predictions and answer key. The next three recompute the numbers of study pages from their rows. The last one runs four studies again from the stored readings of the reader and takes a few minutes.

## What was changed or left out

- Local paths became `<WORK>`, `<LOCAL>`, `<PYTHON>`, `<NT3_HOME>` or `<ERGT_STUDY>`. Privacy notices were removed from notes, except in two plans that are kept byte for byte.
- Stories, sentence templates, names and rows with real relation words are not here. The kinship data derive from CLUTRR and are CC BY-NC 4.0. Rule names such as "daughter + sister" are general knowledge and appear in the LEARN reports.
- Scripts that only replay the data package of the original ERGT study are not here.
- Task briefs, chat messages, review material for human annotators, model weights and databases are not here.
- `L..`, `T..` and `S..` in the brain studies are aliases for relation words, types and rule slots. The list that decodes them is not published.
- Notes say "private", "the owner" or "not pushed" in places. That describes the state on the day they were written.
- The original notes of the reader-integration, kinship-text, crossed-reading and Seed Brain studies mix results with material that is not public. Their pages are summaries. Rows or counts lie beside them where they could be separated.
- Test cases and scripts that came with a task kit are not here. For XR Head 01 and AI Review 01 the rows give the reference and every answer, without the code that was read.
