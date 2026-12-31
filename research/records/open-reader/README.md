# The first open reader

I trained a reader to answer questions about family relationships in short, invented English stories. The first full run used only open data. With seed `21101`, 16,000 training steps took [about 96 minutes on a Tesla T4](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43#issuecomment-8212984218).

## Where the reader went quiet

On the development set the reader answered **485 of 600 questions correctly (80.83%)**, gave **0 wrong answers** and left **115 unanswered**.

All 115 unanswered questions came from stories that used one sentence pattern. It describes a fishing trip and gives the second person's name only after the family relationship and an intervening phrase. The reader answered 26 of the 141 questions in that group. It answered all 459 questions in the other stories correctly.

The development set used a single template for this pattern. We cannot tell from this run whether other ways of delaying the name cause the same difficulty.

## Scope and reproduction

This is the first of four planned runs on invented stories. Tests A and B remain closed. The weights have not been published.

To repeat the run, use the [open-reader code and instructions at the training revision](https://github.com/NasibehAramideh/ERGT/tree/26c89bcb783f12ab4d82dfdd24f514e8920b6e3a/experiments/open_reader) with seed `21101`. [Issue #43](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43) includes the [full development results and counts by sentence form](https://github.com/jalaljafari2009/NovoXpertAGI/issues/43#issuecomment-8186691755).
