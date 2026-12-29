# Do two checkers make the same mistakes?

[Task board](../../../docs/TASKS.md) · [How the families are made](../../benchmarks/family-rules-1/README.md)

> **If you are writing the second checker, please stop here.** This folder contains our definitions. Your work is worth most when you do not know them.

A second checker helps only if it is wrong in *other* places than the first. This program runs two checkers on the same invented families and shows where they agree and differ. It does not say who is right.

**Status: the program is ready, the comparison has not been made.** The second checker does not exist yet. The [example report](example/report.md) compares our checker with a copy of itself that has two deliberate mistakes. These two share all their code and are **not independent**.

## Frozen plan

Sizes and seeds are in [plan.json](plan.json). They and this section are committed before the first comparison of two separate checkers. When the real checker arrives, these numbers are reported first, in this order:

1. **Without an answer:** for each checker, the questions with no readable answer, with `unknown`, and the runs that crashed or hung.
2. **Agreement:** same answer, different answers and only one answers, for each kind of family.
3. **Errors made together,** after the decisions of two people: the number of errors of each checker and of those that both make on the same question. Next to the numbers stands the share of all questions on which at least one is wrong, and the share expected if the errors were unrelated.
4. **Definitions:** differences in which both answers are accepted. They are not counted as errors.

Rules that do not change after the first real run:

- The checker is run as it was handed in. A later version is a new report and does not replace the first.
- **Agreements are checked too.** Where both give the same wrong answer, a comparison only shows agreement. So 200 agreements are checked, a plain random sample of all of them. If none is wrong, the report says that up to 1.5 % of all agreements can still be wrong (95 %, about 3/200). It never says "no shared errors". If some are wrong, it gives the estimate and the upper limit.
- **Two people decide each case,** and at least one of them wrote neither checker. They work from `sheet.json`, which shows the family and the question in mixed order. It shows no answer of a checker and does not say whether the two agreed.
- If the two people differ, the case is `disputed` until a third decision settles it. While one case is open or disputed, no errors are counted.
- One decision about a disagreement counts for all questions with the same two answers, the same link and the same completeness of facts.
- No number is a success or a failure in advance. If the two mostly fail together, that is the result.

## Use

```sh
python -B research/checkers/compare/compare.py run --one "ours={python} -B {here}/ours.py" --two "NAME=command" --out FOLDER
python -B research/checkers/compare/compare.py show blended-003
```

- A checker is any command. It gets the path of one family file as its last argument and prints one JSON line per question. `{python}` is the running Python and `{here}` is this folder.
- `["Ava", "Ben"]` asks what Ava is **to** Ben. `null` means not known, an empty list means none, and one parent in the list means that the other is not known.
- Each family is one process with 10 seconds and 1 MB of output. A question without a readable line is `no answer`. So is a question with two different answers. Lines that were complete before a crash count. After four families in a row on which the checker hangs or does not start, the rest is `not run`.
- `--two` starts a program with your rights. Read a checker from somebody else before you run it.

**Deciding.** The run writes `report.md`, `report.json` and `sheet.json`. Each person gets a copy of the sheet, does not read the report and fills in three fields:

```json
{"about": "case-1a2b3c4d5e", "family": "blended-003", "question": ["P01", "P02"], "link": "parent > child",
 "right": ["brother", "other"], "by": "NAME", "reason": "half-brothers"}
```

`right` lists **every** answer that the person accepts. Two words mean that the definition is open, and `unknown` belongs there if the facts do not settle the answer. The program works out from this who is wrong. Then run it again with `--decisions FIRST.json --decisions SECOND.json`. A decision with `"settles": true` ends a dispute.

## Parts

| File | Content |
|---|---|
| [cases.py](cases.py) | Families: `ordinary`, `blended` and `unknown_facts`. Questions are chosen by the link between two people, such as `parent > child`, and by no relation word |
| [ours.py](ours.py) | Our checker and its definitions. It uses people, parents and partners, and neither the rule table nor code of the brain |
| [faulty.py](faulty.py) | Our checker with deliberate mistakes, only for tests |
| [run.py](run.py) | Runs a checker safely |
| [compare.py](compare.py) | The report |

## Limits

- Our checker and the family generator come from the same project. An error in both would stay hidden here, but not in the second checker.
- The invented world begins with its oldest people: except in `unknown_facts`, their list of parents is empty. Adoption, marriage between relatives and same-sex couples do not occur.
- The upper limit treats questions as independent. Several questions come from one family, so the true limit is somewhat higher.
- Rare links are asked for more often than they occur. The shares describe these questions and not real families.
- A checker that needs almost 10 seconds can give another report on a slower machine.
