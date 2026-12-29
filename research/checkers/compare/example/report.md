# ours and faulty

**Example only. Both checkers are ours and share all their code, so they are not independent.**

8821 questions. This report lists differences and does not say who is right.

## 1. Without an answer

| Checker | no answer | unknown | ok | crashed | hung | flooded | not_started | not_run | unreadable_lines |
|---|---|---|---|---|---|---|---|---|---|
| ours | 0 | 1725 | 300 | 0 | 0 | 0 | 0 | 0 | 0 |
| faulty | 0 | 1722 | 300 | 0 | 0 | 0 | 0 | 0 | 0 |

The columns after `unknown` count runs, one per family, and unreadable lines.

## 2. Agreement

| Families | same answer | different answers | only one answers | neither answers |
|---|---|---|---|---|
| ordinary | 2613 | 354 | 0 | 0 |
| blended | 2729 | 198 | 0 | 0 |
| unknown_facts | 975 | 227 | 3 | 1722 |

## 3. After the decisions of a person

Not computed while decisions are open.

| Different answers: who is wrong | Questions |
|---|---|
| one | 0 |
| two | 0 |
| both | 0 |
| nobody | 0 |
| definition | 0 |
| open | 782 |

| Checked agreements: who is wrong | Questions |
|---|---|
| nobody | 0 |
| both | 0 |
| definition | 0 |
| open | 100 |

## 4. Every kind of disagreement

The link is read from the second person of a question to the first.

| ours | faulty | Link | Questions | Smallest example | Decision |
|---|---|---|---|---|---|
| uncle | nephew | parent > parent > child x2 | 116 | `ordinary-034/P03-P05` |  |
| niece | aunt | parent > child > child x2 | 113 | `ordinary-034/P05-P03` |  |
| nephew | uncle | parent > child > child x2 | 109 | `ordinary-027/P03-P05` |  |
| aunt | niece | parent > parent > child x2 | 100 | `ordinary-009/P02-P01` |  |
| niece | aunt | partner > parent > child > child x2 | 38 | `ordinary-085/P02-P03` |  |
| aunt | niece | parent > parent > child > partner x2 | 37 | `unknown_facts-016/P07-P06` |  |
| nephew | uncle | partner > parent > child > child x2 | 37 | `ordinary-019/P05-P07` |  |
| brother | other | parent > child | 36 | `unknown_facts-016/P02-P11` |  |
| sister | other | parent > child | 33 | `unknown_facts-018/P09-P07` |  |
| uncle | nephew | parent > parent > child > partner x2 | 31 | `ordinary-085/P03-P02` |  |
| niece | aunt | parent > child > child | 13 | `unknown_facts-000/P09-P12` |  |
| nephew | uncle | parent > child > child | 12 | `unknown_facts-028/P03-P04` |  |
| aunt | niece | parent > parent > child | 9 | `unknown_facts-028/P04-P03` |  |
| uncle | nephew | parent > parent > child | 8 | `unknown_facts-010/P05-P03` |  |
| niece | aunt | parent > child > partner > child x2 or partner > parent > child > child x2 | 7 | `unknown_facts-042/P13-P06` |  |
| niece | aunt | partner > parent > child > child | 7 | `unknown_facts-092/P02-P03` |  |
| uncle | nephew | parent > parent > child > partner | 7 | `unknown_facts-046/P09-P13` |  |
| aunt | niece | parent > parent > child > partner x2 or parent > partner > parent > child x2 | 6 | `unknown_facts-040/P01-P07` |  |
| nephew | uncle | parent > child > child > partner x2 or partner > parent > child > child x2 | 6 | `ordinary-013/P10-P13` |  |
| nephew | uncle | partner > parent > child > child | 6 | `unknown_facts-095/P07-P01` |  |
| nephew | uncle | parent > child > partner > child x2 or partner > parent > child > child x2 | 5 | `unknown_facts-040/P07-P01` |  |
| niece | aunt | parent > child > child > partner x2 or partner > parent > child > child x2 | 5 | `ordinary-033/P20-P06` |  |
| uncle | nephew | parent > parent > child > partner x2 or partner > parent > parent > child x2 | 5 | `ordinary-026/P17-P13` |  |
| aunt | niece | parent > parent > child > partner | 3 | `unknown_facts-088/P12-P07` |  |
| aunt | niece | parent > parent > child > partner x2 or partner > parent > parent > child x2 | 3 | `ordinary-033/P13-P10` |  |
| nephew | uncle | parent > child > child x2 or partner > child > partner | 3 | `blended-019/P12-P32` |  |
| aunt | niece | parent > parent > child x2 or partner > parent > partner | 2 | `unknown_facts-089/P03-P10` |  |
| nephew | uncle | child > partner > parent > child or partner > parent > child > child x2 | 2 | `blended-071/P13-P22` |  |
| nephew | uncle | parent > child > partner > child or partner > parent > child > child | 2 | `blended-018/P57-P23` |  |
| nephew | uncle | parent > child > partner > child x2 or partner > parent > child > child | 2 | `unknown_facts-086/P05-P02` |  |
| niece | aunt | parent > child > child x2 or partner > child > partner | 2 | `blended-046/P17-P33` |  |
| niece | aunt | parent > child > partner > child x2 or partner > parent > child > child | 2 | `unknown_facts-094/P19-P03` |  |
| aunt | niece | parent > parent > child > partner or parent > parent > partner > child | 1 | `unknown_facts-041/P30-P63` |  |
| aunt | niece | parent > parent > child > partner x2 or partner > parent > parent > child | 1 | `unknown_facts-044/P22-P17` |  |
| nephew | uncle | parent > partner > child > child or partner > parent > child > child x2 | 1 | `blended-071/P40-P32` |  |
| niece | aunt | child > partner > parent > child or partner > parent > child > child x2 or partner > partner > child > partner | 1 | `blended-018/P12-P25` |  |
| niece | aunt | child > partner > parent > child x2 or partner > parent > child > child x2 | 1 | `blended-041/P05-P34` |  |
| niece | aunt | child > partner > parent > child x3 or partner > parent > child > child x2 | 1 | `blended-001/P31-P26` |  |
| niece | aunt | parent > child > child > partner x2 or parent > child > partner > child x2 or partner > parent > child > child x2 | 1 | `blended-018/P42-P07` |  |
| uncle | nephew | parent > child > partner > parent or parent > parent > child > partner x2 or partner > parent > parent > child x2 | 1 | `blended-049/P25-P18` |  |
| uncle | nephew | parent > child > partner > parent x2 or parent > parent > child > partner x2 | 1 | `blended-044/P20-P02` |  |
| uncle | nephew | parent > parent > child > partner or parent > partner > parent > child x2 | 1 | `unknown_facts-024/P15-P14` |  |
| uncle | nephew | parent > parent > child > partner x2 or partner > parent > partner > partner | 1 | `blended-071/P02-P38` |  |
| uncle | nephew | parent > parent > child x2 or partner > parent > partner | 1 | `blended-017/P27-P34` |  |
| unknown | other | parent > child | 3 | `unknown_facts-018/P07-P09` |  |

## 5. Both answers for each relation

| ours says | Questions | faulty says the same | faulty says something else |
|---|---|---|---|
| father | 197 | 197 |  |
| mother | 207 | 207 |  |
| son | 216 | 216 |  |
| daughter | 188 | 188 |  |
| brother | 201 | 165 | other 36 |
| sister | 169 | 136 | other 33 |
| husband | 179 | 179 |  |
| wife | 191 | 191 |  |
| grandfather | 137 | 137 |  |
| grandmother | 125 | 125 |  |
| grandson | 130 | 130 |  |
| granddaughter | 127 | 127 |  |
| uncle | 172 | 0 | nephew 172 |
| aunt | 162 | 0 | niece 162 |
| nephew | 185 | 0 | uncle 185 |
| niece | 191 | 0 | aunt 191 |
| father-in-law | 142 | 142 |  |
| mother-in-law | 135 | 135 |  |
| son-in-law | 141 | 141 |  |
| daughter-in-law | 143 | 143 |  |
| other | 3758 | 3758 |  |
| unknown | 1725 | 1722 | other 3 |
| no answer | 0 | 0 |  |
