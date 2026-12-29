# Do two checkers make the same mistakes?

[Task board](../../../docs/TASKS.md) · [How the families are made](../../benchmarks/family-rules-1/README.md)

> **If you are writing the second checker, please stop here.** This folder contains our definitions. Your work is worth most when you do not know them.

A second checker helps only if it is wrong in *other* places than the first. This program runs two checkers on the same invented families and shows where they agree and differ. It does not say who is right.

**Status: the program is ready, the comparison has not been made.** The second checker does not exist yet. The [example report](example/report.md) compares our checker with a copy of itself that has two deliberate mistakes. These two share all their code and are **not independent**.

## Frozen plan

Sizes and seeds are in [plan.json](plan.json). They and this section were committed before the first comparison. When the real checker arrives, these numbers are reported first, in this order:

1. **Without an answer:** for each checker, the questions with no readable answer, with `unknown`, and the runs that crashed or hung.
2. **Agreement:** same answer, different answers and only one answers, for each kind of family.
3. **Errors made together,** after the decisions of a person: the errors of each checker, those that both make on the same question, and their share of all questions on which at least one is wrong. Beside it stands the share expected if the errors were unrelated.
4. **Definitions:** differences in which both can be right. They are not counted as errors.

Rules that do not change after the first real run:

- The checker is run as it was handed in. A later version is a new report and does not replace the first.
- **Agreements are checked too.** Where both give the same wrong answer, a comparison only shows agreement. A fixed sample of 100 agreements, spread over all answers, goes to a person. The total is estimated from it, with a weight for each answer.
- The person decides from the family file, before seeing which checker gave which answer. `both` means that both are wrong.
- While one decision is open, the share is not computed.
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

**Decisions** are a JSON list, given with `--decisions FILE`:

```json
[{"about": "brother | other | parent > child", "wrong": "definition", "by": "NAME", "reason": "half-brothers"}]
```

`about` is one kind of disagreement or one question, as printed in `report.json`. `wrong` is `one`, `two`, `both`, `nobody` or `definition`. A decision about one question goes before one about its kind. `nobody` fits when `unknown` is only more careful than the other answer.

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
- Rare links are asked for more often than they occur. The shares describe these questions and not real families.
- A checker that needs almost 10 seconds can give another report on a slower machine.
