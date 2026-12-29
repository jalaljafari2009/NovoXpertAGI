# The rows behind the LEARN and brain studies

**This folder is not under the MIT licence of the repository. Data: CC BY-NC 4.0. Code files in this folder: MIT.** Details and credit to CLUTRR are in [NOTICE.md](NOTICE.md).

The [records](../records/README.md) tell what happened in LEARN01, LEARN02, LEARN02-B and Brain 01.1 to 01.9 and Parallel-01. This folder lets you check it. For Parallel-01 the large panels are release files. Every link the reader found, every question, every simulated reply and every answer is here, together with code that computes the published numbers again. You need Python and nothing else.

## Check a number in three commands

```sh
cd research/data
python check_data.py                 # digests, fields, and one or more headline numbers of all thirteen studies
python replay_study.py brain-01.8    # the whole decision chain of one study, from readings to verdict
```

Python 3.10 or later, standard library only, no network, no model. `check_data.py` works the numbers out from the rows and then compares them with the published ones. The replay ends with `ALL EQUAL` or names the difference. `python example.py` follows one case, explained below.

## What was tested

A reader model turns a short story about a family into a graph: people are nodes and relations are links. A small solver answers questions such as "what is p7 to p2?" by following links and rules. Two things can go wrong. The reader can misread a link, and a rule can be missing or wrong.

The studies ask what one checked question is worth in that situation. Which question should be asked? What may be learned from the reply? How is a wrong lesson found, repaired and taken back?

One row is one decision: a story as it was read, a question with its reply, or an answer before and after a lesson, beside the reference answer. Nothing is averaged.

## The studies

Intervals and p values are given where the records have them.

| Study | Question | Size | Main result | Verdict as recorded |
|---|---|---|---|---|
| [LEARN01](../records/learn01/README.md) | Can the graph learn a missing rule from a checked answer? | 136 fresh and 67 old stories, 4 rules | 50 of 68 decisions gained, 0 lost of 448. First question right in 30 of 71, frequency rule 37 | Partial, 75 % needed |
| [LEARN02](../records/learn02/README.md) | Can elimination find the rule? Do edges matter? | 358 stories, 20 trained readers, 5 rules | 84 of 86 decisions gained, 1 newly wrong of 560. Mean share .957 with edges, .748 trained without, p = 0.029 | Supported. No difference shown against one Transformer reader |
| [LEARN02-B](../records/learn02b/README.md) | Are the chosen questions more useful? | 84 stories, 60 episodes, 17 readers or variants | Net gains 228, 204, 228, 180, and 0 with shuffled edges. 8 questions instead of 53 | No, 5 of 8 rules. Transfer yes, 4 of 4 |
| [01.1](../records/brain-01.1/README.md) | Does remembered experience repair readings? | 900 scored stories | 0 repairs. A missing or incompatible inverse link flags misreadings: precision 75 %, recall 65 % | Utility gate failed, memory loop passes |
| [01.2T](../records/brain-01.2T/README.md) | Ask where the decision depends on it? | 400 stories, 50 questions per 200 | Right answers: 371 with no question, 382 when asking the most suspicious link, 393 when asking the decision path. 12 stories to 1, p = 0.003 | Answer gain at graph cost, no promotion |
| [01.3](../records/brain-01.3/README.md) | What should one fallible check buy? | 400 stories, 5 % false replies, 10 repeats | 374 with no question, 378.6 suspicious link, 387.1 decision path | Value of the probe unresolved, reserve for later not supported |
| [01.4](../records/brain-01.4/README.md) | One question, then new families after a restart? | 8 episodes, 136 stories | 41 answers gained, 1 lost, where 58 were possible | Transfer shown on this panel. Safe correction not passed |
| [01.5](../records/brain-01.5/README.md) | What if a rule contradicts an old answer? | 136 episode stories. 452 longer stories in which 25 answers changed | Ask, else keep: 18.5 of 25 right, against 13 for keep and 11 for accept. Right minus wrong, against keep: +11, interval 2 to 22, exact p = 0.063 | Withdrawal repaired in an isolated copy. Few stories |
| [01.6](../records/brain-01.6/README.md) | Can one question stop a wrong lesson? | 208 stories, 4 twin pairs, 14 false lessons | Right minus wrong: 86 never learned, 22 lesson unchecked, 61 with one question | Supported by the registered rule, direction largely built in. Two other questions open |
| [01.7](../records/brain-01.7/README.md) | Can half a wrong lesson be repaired? | 448 stories, 11 mixed lessons | Relearned: 274 right and 41 wrong. Without replacement: 234 and 39 | Do not expand: two new wrong answers |
| [01.8](../records/brain-01.8/README.md) | Reread the fact or repair the rule? | 456 stories, 4 pairs | With two wrong rules, "keep what is not refuted" serves 70 wrong answers, relearning 6, no check 164 | Inconclusive: 2 of 4 pairs informative, 3 needed |
| [01.9](../records/brain-01.9/README.md) | Does choosing the third question help? | 3,560 stories, 46 episodes, 3 reader seeds | Targeted minus uniform choice: 0, interval 0 to 0, in 11 pairs. A third question was allowed in only 2 of 17 mixed histories. If one shared checker is wrong, repair lowers the score on clean lessons by 0.399, 95 % interval 0.326 to 0.474 | No gain shown, and uninformative. Deployment blocked |
| [Parallel-01](../records/parallel-01/README.md) | Is a planned pair of questions better? Do shared lessons, many records and one joined run work? | five lanes; 24 blocks and 2,304 targets in each of the two learning comparisons | Pair minus split +0.0321, slot interval -0.0010 to +0.0759. Shared minus local +0.0004, block interval -0.0373 to +0.0369 | No gain shown for the pair. Equivalence not shown for sharing. Deployment blocked |

Failures stay in. So do wrong first versions: Brain 01.3 keeps `scores-FIRST-WRONG-misindexed` beside the corrected scores.

## One case, from reading to answer

`python example.py` follows story `st00546` of Brain 01.2T. These are real rows. `L..` stands for a relation word, `p..` for a person.

**1. The story and its question**, `brain-01.2T/stories.jsonl.gz`. Eight people. What is p7 to p2?

**2. What the reader found**, `readings.jsonl.gz`. Fourteen links, and among them this pair:

```json
[2,6,"L15"]  [6,2,"L11"]
```

**3. What was true**, `true-relations.jsonl.gz`. There is no direct link between p2 and p6. The reader invented one, in both directions, so the two halves support each other.

```text
true:   p2 --L15--> p5 --L11--> p3 --L06--> p6 --L11--> p7
read:   the same path, and the false short cut p2 --L15--> p6
```

**4. The wrong answer.** The solver takes the cheapest path, p2 to p6 to p7, and says `L10` at cost 2. The reference is `L16`.

**5. The question**, `replies.jsonl.gz`. Arm T asks about links that decide the answer. The short cut is its second question:

```json
{"arm":"T","relations":4,"step":2,"group":[[2,6,"L15"],[6,2,"L11"]],"proposal":false,"rank":2,"reply":false,"story":"st00546"}
```

**6. The repair.** `"reply":false` means NO. The pair is removed, the solver takes the long path and says `L16` at cost 4, which is right. Arm H, which looks only for suspicious links, reached this pair at question 14.

This is one case that went well. The table above says how often it did.

## What is in the folder

| Path | Content |
|---|---|
| `learn01`, `learn02`, `learn02b` | rows, one file per kind |
| `brain-01.1` to `brain-01.6` | rows, one file per kind |
| `brain-01.7` to `brain-01.9` | `data/` with the rows, and `code/` as it ran |
| `parallel-01` | rows of five lanes, without the large panels. The code is in the [record](../records/parallel-01/README.md) |
| [FIELDS.md](FIELDS.md) | every file and every field |
| `vocabulary-aliases.json` | the rule structure behind the aliases, without words |
| `check_data.py`, `replay_study.py`, `example.py` | the checks above |
| [RELEASE-ASSETS.md](RELEASE-ASSETS.md) | three readings of Brain 01.9 that are too large for git, needed only for its full replay, and the six zips of Parallel-01, needed for its replay |
| `SOURCES.json`, `SHA256SUMS` | origin of every data file, and digests |

Files were compressed again and some were reduced to aliased fields, so their digests can differ from the [list in the records](../records/DATA.md). `SOURCES.json` gives the original digest beside the new one. Every `.gz` opens with `gzip -dc FILE | head`, or in Python with `gzip.open`.

To replay Brain 01.9:

```sh
python replay_study.py brain-01.9 --tables-only              # totals, intervals and decision, no release file
python replay_study.py brain-01.9 --main --assets FOLDER     # primary route from the readings, two release files
```

## What you can use it for

- Try your own rule for choosing a question, and compare it with ours on the same readings.
- Study the errors of a relation reader: each link has its score and evidence, beside the true links.
- Test methods that withdraw or repair learned rules when a source turns out to be wrong.
- Teach or practise checking a result: recompute it, find a weak spot, tell us in an issue.

## Limits

- **Synthetic stories.** Families and stories were generated from templates. Nothing here is about real people.
- **Simulated checkers.** Every reply comes from a program that knows the reference, with errors added on purpose. No human or outside service was asked.
- **Mostly one reader seed.** Brain 01.9 has three, the seed lane of Parallel-01 two, LEARN02 and LEARN02-B have four for each compared reader. Stories and lessons repeat inside episodes, so rows are not independent. Use the episode or the twin pair as the unit.
- **Closed panels.** The answers are public now. These stories are [no longer valid as a blind test](../records/CLOSED-PANELS.md). For a new claim, make new stories.
- **Aliases are not secrecy.** The rules of family relations are well known, so the aliases can probably be decoded. They keep rows free of words and are not a protection.
- **No story text.** You can check everything after the reading, but not the reading itself. The reader's weights and word vectors are not here.
- Checks and replays use our own code and rules. That is a recount, not an independent replication.

The LEARN rows leave out the total score files, the step logs and the manifests, because the [records](../records/README.md) already hold the totals.

## How to cite

> NovoXpertAGI contributors (2026). *Rows of LEARN01 to LEARN02-B and Brain 01.1 to 01.9: checked questions, learned rules and their repair on synthetic kinship graphs.* NovoXpertAGI repository, folder research/data. https://github.com/jalaljafari2009/NovoXpertAGI. CC BY-NC 4.0.

Add the commit you used, and please cite CLUTRR too (Sinha and others, EMNLP 2019, full reference in [NOTICE.md](NOTICE.md)).
