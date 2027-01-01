# The first open reader

I trained a reader to answer questions about family relationships in short, invented English stories. The first full run used only open data. With seed `21101`, 16,000 training steps took [about 96 minutes on a Tesla T4](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43#issuecomment-8212984218).

## Where the reader went quiet

On the development set the reader answered **485 of 600 questions correctly (80.83%)**, gave **0 wrong answers** and left **115 unanswered**.

All 115 unanswered questions came from stories that used one sentence pattern. It describes a fishing trip and gives the second person's name only after the family relationship and an intervening phrase. The reader answered 26 of the 141 questions in that group. It answered all 459 questions in the other stories correctly.

The development set used a single template for this pattern. We cannot tell from this run whether other ways of delaying the name cause the same difficulty.

## All four development runs

All four runs finished. With the same training recipe, the reader answered 485 of 600 validation questions correctly in the first run and 151 in the fourth. In the fourth run it gave more wrong answers than right ones.

The [four-run report](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43#issuecomment-8276729738) gives the mean training `total_loss` over steps 15,901 through 16,000. Validation loss was not logged. Each result shows **right / wrong / unanswered** and the percentage of correct outcomes.

| Seed | Final training loss | Validation (600) | Delayed wording (141) | `dev_t1` (500) | `dev_t4` (200) |
| --- | ---: | --- | --- | --- | --- |
| 21101 | 0.00000271 | 485 / 0 / 115 (80.83%) | 26 / 0 / 115 (18.44%) | 500 / 0 / 0 (100%) | 0 / 0 / 200 (100%) |
| 22307 | 0.036014 | 446 / 7 / 147 (74.33%) | 0 / 0 / 141 (0%) | 437 / 28 / 35 (87.40%) | 0 / 0 / 200 (100%) |
| 23509 | 0.069324 | 343 / 58 / 199 (57.17%) | 9 / 5 / 127 (6.38%) | 309 / 40 / 151 (61.80%) | 0 / 0 / 200 (100%) |
| 24733 | 0.250118 | 151 / 155 / 294 (25.17%) | 23 / 45 / 73 (16.31%) | 103 / 87 / 310 (20.60%) | 0 / 0 / 200 (100%) |

The 141 delayed questions are part of validation. The wording in `dev_t1` comes from the training pool. In `dev_t4` a link is missing, so leaving the question unanswered is correct. All four runs left all 200 such questions unanswered.

## Scope and reproduction

Only seed `21101` reached near-zero training loss. That is [the team's evidence](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43#issuecomment-8277626633) that one of the four runs fitted its training stories. We are investigating why the other three finished at higher losses. Tests A and B remain closed. The weights have not been published.

To repeat the run, use the [open-reader code and instructions at the training revision](https://github.com/NasibehAramideh/ERGT/tree/26c89bcb783f12ab4d82dfdd24f514e8920b6e3a/experiments/open_reader) with seed `21101`. [Issue #43](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43) includes the [full development results and counts by sentence form](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43#issuecomment-8186691755).
