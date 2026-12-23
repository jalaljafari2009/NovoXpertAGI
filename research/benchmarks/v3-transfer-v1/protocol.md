# V3 transfer study · frozen design, no data yet

[Design 3.0](../../../docs/V3.md) · [Status](../../../docs/STATUS.md) · [Source manifest](sources.json) · [Audit template](audit-template.csv) · [Earlier protocol](../skill-transfer-v1/protocol.md)

**Status: proposed, frozen before any scoring. Frozen on 23 December 2026 at the migration branch.** No record has been audited, no source has been obtained and no result exists. This page fixes the design so that no later choice can be tuned on outcomes. The earlier [skill-transfer-v1](../skill-transfer-v1/protocol.md) protocol, its five mixes, its caps and its 80% exact-graph threshold stay unchanged for their own study.

## 1. The 100-record audit comes first

| Item | Frozen rule |
|---|---|
| Size | 80 eligible coding candidates and 20 independent controls. |
| Second label | At least 20 records receive a label from a second, different person. An agent rereading its own work is not independent review. |
| Counts reported separately | Reviewed, double-reviewed, conflicting, unverifiable and missing. Unavailable records count as missing. No record is invented to reach 100. |
| Columns | [audit-template.csv](audit-template.csv), one row per parent episode. |
| Exclusion | The audit set never enters final scoring. |
| Sources | Only those in [sources.json](sources.json) with recorded permission. OpenCodeInstruct is a candidate pending license review. StarCoder2 self-instruction is a reserve. |

## 2. Later partition envelope (planning only)

If the audit justifies it, at most 2,000 additional parents: about 1,000 reader and seed, 400 acquisition, 300 development and 300 sealed. Families are split before augmentation. No acquisition lesson may enter the seed. A sealed family is never inspected by anyone who tunes a policy.

## 3. Trial

1. Donor A meets a failure and may obtain at most one checkable observation or one teacher reply that contains a contrast. A complete supplied rule counts as assistance, not induction.
2. Offline recipient B receives only the owner-reviewed lesson and a compatible seed. No teacher, no founder service, no donor history.
3. Arms: no lesson, retrieved test, ordinary typed rule, induced lesson. Add both constant answers and unconditional application where relevant.
4. Planner comparisons hold tools and budgets fixed. Reader comparisons hold input and solver fixed and include a matched no-edge reader and a matched conventional reader where justified.
5. Repeat after withdrawing the lesson and after unrelated updates.

## 4. Scoring

Primary: independently verified completions without a live teacher over **all assigned tasks**. An unanswered task stays in the denominator. Also report assisted completion, coverage, false acceptance on unsupported cases, wrong accepted answers, correct abstentions, negative transfer, acquisition failures, latency and total cost. Report paired gains and losses per independent family with 95% intervals. Score fact retrieval, restoring an existing rule, teacher-supplied rules, induction and composition separately.

Proposed advancement margins (design 3.0 §15): at least +5 points of independent completion over the strongest matched simple method, at most −1 point of assisted completion and at most +1 point of the agreed false-acceptance measure. A rehearsal cannot pass this gate.

## 5. What the rehearsal in this repository is not

The shop receipts case in `core/orchestration/rehearsal.py` is public and solution-bearing. It exercises plumbing with a labelled fixture reader. It is excluded from every evaluation split.
