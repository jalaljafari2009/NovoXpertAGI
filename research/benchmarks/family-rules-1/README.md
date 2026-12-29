# family-rules-1: how the starting package was checked

[Install a package of rules](../../../docs/specifications/reader-port.md#install-a-package-of-rules) · [Package file](../../../applications/cli/data/family-rules-1.json) · [Task board](../../../docs/TASKS.md)

**Result.** Three journals answered the same 3,000 questions about new invented families, 1,500 of each kind. The empty journal answered none.

| Installed | Ordinary families | Blended families | Questions answered |
|---|---|---|---:|
| `always`, 38 rules | 71 right, 0 wrong | 58 right, 0 wrong | 4 % |
| `always` and `usual`, 100 rules | 419 right, 0 wrong | 458 right, **46 wrong** | 31 % |

The safe rules answer little. The larger set answers more and is wrong in some blended families. A package is a start and does not replace rules learned from checked cases.

The package holds rules such as `brother + daughter = niece`. Nobody wrote a list. [build.py](build.py) tries all 400 pairs of the 20 relation words on [invented families](families.py) and sorts what it finds:

| Group | Rules | Meaning | Installed |
|---|---:|---|---|
| `always` | 38 | True in every case, also in blended families | By default |
| `usual` | 62 | True when each person has one partner. Has counterexamples in blended families | Only with `--also usual` |
| `never` | 24 | True only when one side of the family is missing, or for blood relatives only | Never |

Every rule in the file has its limits, how often it was true (`checked`: true cases, all cases) and, unless it is in `always`, a counterexample. Blended families have half-siblings, earlier partners and unmarried parents.

## What the package changes

[effect.py](effect.py) installs the package with the real command and asks 3,000 questions about new families: a path of two, three or four relations between different people. An answer over three or four relations needs two or three rule applications. Each row covers 500 questions.

**Ordinary families** (`both_sides`)

| Relations | Journal | Wrong | Right | Open |
|---:|---|---:|---:|---:|
| 2 | empty | 0 | 0 | 500 |
| 2 | `always` | 0 | 63 | 437 |
| 2 | `always` and `usual` | 0 | 256 | 244 |
| 3 | `always` | 0 | 8 | 492 |
| 3 | `always` and `usual` | 0 | 112 | 388 |
| 4 | `always` | 0 | 0 | 500 |
| 4 | `always` and `usual` | 0 | 51 | 449 |

**Blended families** (`blended`)

| Relations | Journal | Wrong | Right | Open |
|---:|---|---:|---:|---:|
| 2 | empty | 0 | 0 | 500 |
| 2 | `always` | 0 | 52 | 448 |
| 2 | `always` and `usual` | **20** | 265 | 215 |
| 3 | `always` | 0 | 6 | 494 |
| 3 | `always` and `usual` | **17** | 138 | 345 |
| 4 | `always` | 0 | 0 | 500 |
| 4 | `always` and `usual` | **9** | 55 | 436 |

The empty journal answers nothing at any length.

- **The default is safe here and weak.** It gave no wrong answer. It answered 129 of 3,000 questions, 14 of the 2,000 that need more than one rule application, and none over four relations.
- **`usual` answers more and is sometimes wrong.** In blended families 46 of its 504 answers were wrong, about 1 in 11.
- Many open questions cannot be answered at all, because none of the 20 words is true. [effect.json](effect.json) counts them as `open_no_word`. Every question and answer is in [effect-rows.csv](effect-rows.csv).

## Limits

- "No counterexample was found" is not a proof.
- Not modelled: adoption, marriage between relatives, same-sex couples.
- The questions come from the same generator as the rules, with other seeds. They show what the package does, not how often a case occurs among people.
- The relations are given as correct. No reader ran and ERGT was not measured.
- The seed and the sizes were committed before the first run. That run never ended, because some families are too small for a path of four relations. It gave no result. Such families are now left out, which was committed before the second run.

## Reproduce

```sh
python -B research/benchmarks/family-rules-1/build.py --check
python -B research/benchmarks/family-rules-1/effect.py --check
python -B -m unittest discover -s tests/reproducibility -p test_family_rules.py
```

The first command takes about half a minute on four cores. The test repeats the sorting with fewer families and other seeds, and answers all stored questions again.
