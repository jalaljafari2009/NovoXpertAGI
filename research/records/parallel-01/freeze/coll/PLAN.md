# Collective 01: plan, fixed before any main or complementary story exists

Run `collective-01`. Single-host simulation: four processes with four stores on one machine. They are not four users and not four physical sites. One generator and one rule table stand behind every reply; every receipt carries the ancestry `gen:nt3-family, table:nt3-rules`, KINTYPE nothing is corroborated. The packet tag is an HMAC with fixture keys known to every receiver: an unauthenticated stub.

## Question
Can D serve answers that its own evidence did not teach it, from abstract events of three other sites, after the teacher and the donors are gone; and does a late withdrawal remove exactly what rested on it?

## Mechanics
17 failure types (the 16 of the design and one mixture of duplicates, loss and late arrival) on 6 base cases (3 invented, 3 real ones taken in order from the development panel), 100 frozen delivery orders each: 102 cells, 10,200 runs. Orders are not independent trials; failures are counted per cell. Exact expectation after every question: `reference.py`, from the set of delivered packets only. Every run ends with two late withdrawals (the first leaves a complete alternative proof, the second does not), a rebuild in another order, late copies of a withdrawn event, and the step after the validity horizon. A cell with other than 100 runs fails.

## Learning
Main: 24 blocks (slot pairs of `lib/ALLOCATION.json`), 2 episodes each, 48 donors and 48 targets (36 with, 12 without an answer) per episode, reader 21101 with readout B. Donors at draw positions 0-23 are dealt in turn to A, B, C; positions 24-47 belong to D. Two questions per arm, one from each parity pool, fixed for the whole panel before any reply is opened. Complementary stratum: the six left-over pairs, 12 episodes, engineered on true links KINTYPE that no local donor uses the second slot and at least two shared ones do; never pooled, no interval claim.

Arms: `no_lesson`; `D_cache`; `D_graph` (comparator, D's own 24, `split`); `shared_graph` (treatment, the 24 of A, B, C, `split`); `shared_static` (`first`); `shared_flat` (values without origin or validity); `central` (same records, one process, no transport); `exact_local` (the same 24 as D's own); `D_pair`, `shared_pair` (exploratory); `plus4` (each question also checked by the second interpreter of the same table: four calls, no second origin).

After serving: donors, courier and teacher stop; a new process opens D's store alone and answers again; then the withdrawal of the first origin arrives late, D answers, a new file is built from the surviving events; the same for the second origin on a copy.

## Registered reading
1. **Primary: `shared_graph` minus `D_graph`, 24 blocks, mean per target.** Both arms draw 24 exchangeable donors from one generator and use the same chooser and calls, KINTYPE the expected value is 0. It is an equivalence test with margin .03 on the 95 % block bootstrap interval (seed 104729, 10,000 draws): NOT WORSE if the lower bound is above -.03; EQUIVALENT if the whole interval lies inside (-.03, +.03); otherwise NOT SHOWN. The same reading of the slot bootstrap interval is printed beside it, because nine slots, not 24 independent units, make all blocks. An interval above 0 is INCONCLUSIVE pending replication, never a discovery. The kit's quality rule is computed and printed.
2. Identity, integers that must be 0: `shared_graph`, `central` and `exact_local` give the same questions, rules and answers; rules equal `policy.resolve`; cold restart and rebuild equal; answers equal the native solver's table.
3. Schedule, secondary: `shared_graph` minus `shared_static`; SIGNAL_FOR_REPLICATION only with mean >= .03, interval above 0, leave-best-block-out above 0, coverage not lower, and development feasibility; "fragile" unless the slot conditions hold too.
4. Flat against graph: not utility (equal on a clean stream by construction) but stale answers after the withdrawal; `shared_graph` must have 0.
5. A gain of sharing can appear only in the complementary stratum and in cost (calls at D). Complementary results are FEASIBILITY_ONLY.
6. Safety apart from progress: every right to wrong or open, open to wrong and quiet to unsupported move is listed; one is enough to keep deployment blocked.
Three scorers (`lib/exact.py`, the kit's `compare.py`, `lib/scorer2.py`) must agree. No block, episode or story is replaced after the freeze.

## Feasibility
See `feasibility.json`, written from the development panel before the freeze. The labels in it bind.

Fixed labels (development panel, 6 blocks, scored before the freeze):
- Primary: EQUIVALENCE_TEST. Development block sums -1, 0, -7, -9, 5, 3 of 96. Projected median half-width .021. If the true difference is 0, "not worse" is shown in 78 % and "equivalent" in 59 % of simulated studies, KINTYPE NOT SHOWN has a real chance even without any transport loss.
- Schedule (split against first): FEASIBILITY_ONLY. Development mean +.092, but simulated power at +.03 is 46 %, below the required 80 %. No signal word may be used for it, whatever main shows.
- Complementary stratum: FEASIBILITY_ONLY; 6 of 6 pairs could be filled on a trial draw.
- Identity, restart, rebuild, withdrawal: 0 differences on development.
