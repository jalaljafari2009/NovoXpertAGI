# Data dictionary

What every file and field means. All `.jsonl.gz` files hold one JSON object per line. `check_data.py` tests that every first-level field of every row file is explained here. The plans in the [records](../records/README.md) define the rules behind the numbers.


## Common terms

Terms that mean the same in every study.

| Term | Meaning |
|---|---|
| `L01` to `L20` | aliases of the 20 relation words. Each has a type (`T01` to `T10`) and one of two forms (`a`, `b`). The form belongs to the person at the end of the link |
| `T01` to `T10` | aliases of relation types |
| `vocabulary-aliases.json` | the structure without words. `words`: type and form of each label. `inverse`: the type in the other direction. `rules`: composition, `T03+T08` gives the type of a link from A to C when A to B is `T03` and B to C is `T08`. `slots`: rules that belong together and can be hidden or taught as one unit. `score_order`: column order of all reader scores. `order`: fixed order of labels used for ties |
| `S00` to `S10` | alias of a slot, the position in `slots` |
| link | `[from, to, label]`: in the story, person `to` is the `label` of person `from`. Files of true links in 01.1 to 01.3 use `[from, label, to]` |
| person | a number, or `p` and a number. It is the position in this story only |
| `null` as an answer | the graph has no answer: no path, or a tie |
| `null` as a reference | the question has no answer under the rules of the study. The right behaviour is not to answer |
| story id | an opaque id. Ids of different studies are separate |
| `family-...` | opaque id of the made-up family behind a story. Two receipts of one family count as one source |
| right, wrong, open | answer equal to the reference, another answer, no answer |
| accepted, quiet | for questions without a reference: an answer was given, no answer was given |
| `seconds` | wall time |
| `target_teacher_attempts` | how often a held-out question asked the checker. Always 0 |
| `identical_replay` `same_bits` | a second pass of the reader gave the same bits |

**Reader evidence.** `anchor` is the index of the token where a link was read, `slot` the reader slot there, `score` the raw score, `ties` the number of tied positions, `residual` the difference between a rebuilt and the original score. `source` and `target` are `[log-probability of the person, largest share of one mention, number of mentions]`. `margin` is the score of the label minus the best other label. Do not confuse the reader slot with a rule slot.

## brain-01.1

Plan and verdict: [record](../records/brain-01.1/README.md).

| File | Rows | Content |
|---|---:|---|
| `fg-stories.jsonl.gz` | 1300 | arms F and G: calibration, donor and scored stories without text |
| `fg-calibration.jsonl.gz` | 100 | links and answer of every arm on every story |
| `fg-scored.jsonl.gz` | 900 | links and answer of every arm on every story |
| `fg-true-relations.jsonl.gz` | 1300 | true links [from, label, to] and the answer |
| `fg-stage0.json` |  | arm F: learned contrast from donors |
| `fg-stage1.json` |  | calibration totals |
| `fg-scores.json` |  | totals on the 900 scored stories |
| `e-stories.jsonl.gz` | 15 | arms C, D, E: the 15 cases without text |
| `e-true-relations.jsonl.gz` | 15 | true links and the answer of the 15 cases |
| `e-assigned.json` |  | order of the sealed cases |
| `e-calibration-locked.json` |  | calibration readings |
| `e-calibration.json` |  | utility gate |
| `e-donors.json` |  | donor evidence and snapshot |
| `e-panel.json` |  | links and answers of C, D, E |
| `e-t1.json` |  | identity test |
| `e-t3-locked.json` |  | sealed readings of C, D, E |
| `e-t3.json` |  | report |
| `e-t4a.json` |  | repeat and effect tests |
| `e-t4b.json` |  | copy tests |
| `e-t4c.json` |  | conflict and shared-mistake tests |
| `e-t5.json` |  | withdrawal and restart |
| `dev-sites.jsonl.gz` | 2777 | development sites used to choose the key; the text window is left out, its hash is an alias |
| `dev-stories.jsonl.gz` | 500 | development stories without text, with true links |

| Field | Meaning |
|---|---|
| `C` | base arm |
| `F` | contrast rule |
| `F-down` | control, deletes links that F doubts |
| `F-perm` | F with permuted teaching labels |
| `G` | rereading of flagged links |
| `G-down` | control, deletes flagged links |
| `G-inv` | control, adds missing inverses |
| `G-rand` | control, rereads random unflagged links |
| `accepted` | number of accepted rereadings |
| `answer` | true or given answer label; in fg arms [label or null, solver status] |
| `arms` | one record per arm |
| `built` | how the case was made |
| `cap` | time budget the step was charged to |
| `cells` | number of edge cells the arm changed |
| `chain` | alias of the hash of the relation sequence |
| `cpu` | processor seconds; null where not measured |
| `edges` | links. In readings [from, to, label]; in files of true links [from, label, to] |
| `failed` | true for a step that ended with an error |
| `false` | false links near the site (development) or in the graph |
| `family` | alias of the donor family|
| `flags` | links whose inverse is missing or incompatible |
| `gender` | form alias of the synthetic person, `a` or `b`, needed for the inverse label |
| `id` | story alias (kept field name of the source) |
| `k` | number of relations stated in the story |
| `kind` | type of case, episode or menu |
| `missing` | missing links|
| `names` | positions of the people, the names are replaced |
| `on_site` | the true relation lies on this site |
| `part` | source part (calibration, donor, scored, or development half) |
| `pattern` | alias of the hash of the text window; the window itself is left out |
| `people` | people of the story in stored order |
| `person` | p0, p1, ...; an integer i in a link means person p<i> |
| `question` | [head, tail] of the story's own question (Q1) |
| `rand_accepted` | accepted rereadings of the random control |
| `rel` | links [from, to, label] |
| `replays` | extra reader passes |
| `role` | donor, calibration, fault or sealed |
| `seconds` | wall seconds |
| `shift` | largest change of a pointer score |
| `story` | story alias, one per story content in all studies |
| `target` | in evidence the same for the second person; in files of true links the true answer label, null when none exists |
| `true_links` | true links [from, label, to] |
| `value` | the source record of this story, claim or pair, unchanged apart from aliases |
| `what` | name of the step |

## brain-01.2T

Plan and verdict: [record](../records/brain-01.2T/README.md).

| File | Rows | Content |
|---|---:|---|
| `stories.jsonl.gz` | 400 | the 400 stories without their text |
| `readings.jsonl.gz` | 400 | one reading per story with evidence, logits and the reread of arm A |
| `history-readings.jsonl.gz` | 300 | readings of 300 disclosed Brain 01.1 donor stories (same aliases as there) |
| `claims.jsonl.gz` | 3745 | RETROSPECTIVE identity table: links behind each claim id |
| `tiers.jsonl.gz` | 3745 | tier of every claim |
| `orders.jsonl.gz` | 700 | the fixed lists of 50 questions |
| `lists-summary.json` |  | history rates, trace equality, seconds |
| `replies.jsonl.gz` | 900 | every question and reply of every arm |
| `true-relations.jsonl.gz` | 400 | true links [from, label, to] and the answer |
| `scores.json` |  | totals of every arm, budget and comparison |
| `posthoc.json` |  | post hoc, exploratory inverse-fill control |
| `demo.json` |  | one repair through the private graph |

| Field | Meaning |
|---|---|
| `A` | arm A: the reading after rereading flagged links |
| `accepted` | number of accepted rereadings |
| `anchor` | index of the winning token |
| `arm` | policy name, see the plan |
| `base_seconds` | seconds of the base reading |
| `claim` | claim alias: one link or a link with its exact inverse |
| `cpu` | processor seconds; null where not measured |
| `edges` | links. In readings [from, to, label]; in files of true links [from, label, to] |
| `evidence` | one per link, from the same forward pass, or an error string |
| `failed` | true for a step that ended with an error |
| `gender` | form alias of the synthetic person, `a` or `b`, needed for the inverse label |
| `group` | in 01.2T and 01.3: links of the claim [from, to, label]|
| `id` | story alias (kept field name of the source) |
| `k` | number of relations stated in the story |
| `links` | claims: [from, to, label]; bank: links [from, label, to] |
| `logits` | [from][to][20 label scores]; column order in `vocabulary-aliases.json`, key `score_order`, the no-relation column was not stored |
| `margins` | one per link, same order: score of the emitted label minus the best other label |
| `order` | name of the fixed list, arm/stratum |
| `people` | people of the story in stored order |
| `person` | p0, p1, ...; an integer i in a link means person p<i> |
| `proposal` | suggested answer |
| `question` | [head, tail] of the story's own question (Q1) |
| `rank` | position in the fixed list from 1; in replies the tier at the time of asking, 0.5 for a proposal; null where the arm has none |
| `relations` | number of relations in the stories of this stratum (01.2T, 01.3)|
| `replays` | extra reader passes |
| `reply` | first reply of the simulated checker |
| `residual` | difference between the rebuilt and the original score |
| `same_bits` | a second identical pass gave bit-equal scores |
| `score` | score |
| `seconds` | wall seconds |
| `slot` | index of the winning reader slot |
| `source` | in evidence: [log-probability of the first person, largest share of one mention, number of mentions]|
| `status` | readings: [answer label or null, solver status]; elsewhere the status of a decision or request |
| `step` | position in the log from 1 |
| `story` | story alias, one per story content in all studies |
| `target` | in evidence the same for the second person; in files of true links the true answer label, null when none exists |
| `tier` | 2: in the proof and a NO changes the answer; 1: no answer now and a reply gives one; 0: neither |
| `ties` | number of tied positions |
| `value` | the source record of this story, claim or pair, unchanged apart from aliases |
| `what` | name of the step |

## brain-01.3

Plan and verdict: [record](../records/brain-01.3/README.md).

| File | Rows | Content |
|---|---:|---|
| `stories.jsonl.gz` | 400 | the 400 stories without their text |
| `readings.jsonl.gz` | 400 | one reading per story: links, margins, full logits |
| `claims.jsonl.gz` | 3776 | RETROSPECTIVE identity table: links behind each claim id |
| `tiers.jsonl.gz` | 3776 | tier and proof membership of every claim |
| `orders.jsonl.gz` | 11328 | the fixed orders H, T, W of every claim |
| `lists-summary.json` |  | pool counts, tier moves by the fill, seconds, original digest |
| `replies.jsonl.gz` | 9654 | every locked question and reply of every arm, rate and replica |
| `lock.json` |  | lock digests, seconds per arm, list of 416 conditions |
| `scores.json.gz` |  | CORRECTED scoring (hidden questions re-indexed); this is the valid result |
| `scores-FIRST-WRONG-misindexed.json.gz` |  | FIRST scoring, WRONG for Q2 and Q3; kept as a record |
| `true-relations.jsonl.gz` | 400 | true links of every story; order [from, label, to] |
| `hidden-questions.jsonl.gz` | 400 | CORRECTED positions of Q2 and Q3, answers of Q1, Q2, Q3 |
| `hidden-questions-FIRST-WRONG-misindexed.jsonl.gz` | 400 | frozen file whose Q2 and Q3 positions follow another order of people; answers identical |
| `extra.json` |  | post hoc, exploratory arm TW, totals |
| `made.json` |  | how the stories were made |
| `prior.json` |  | prior of arm D |

| Field | Meaning |
|---|---|
| `answers` | true answers of Q1, Q2, Q3|
| `applied` | reply that entered the state: true, false, or null for none |
| `arm` | policy name, see the plan |
| `charge` | cost of the check in the loop arms |
| `claim` | claim alias: one link or a link with its exact inverse |
| `cpu` | processor seconds; null where not measured |
| `edges` | links. In readings [from, to, label]; in files of true links [from, label, to] |
| `end` | budget spent after this item |
| `error_rate` | simulated checker error |
| `failed` | true for a step that ended with an error |
| `gender` | form alias of the synthetic person, `a` or `b`, needed for the inverse label |
| `group` | in 01.2T and 01.3: links of the claim [from, to, label]|
| `id` | story alias (kept field name of the source) |
| `in_proof` | the claim lies in a minimum proof of the current or tied answers |
| `k` | number of relations stated in the story |
| `lengths` | path lengths of Q1, Q2, Q3 on the true graph |
| `links` | claims: [from, to, label]; bank: links [from, label, to] |
| `logits` | [from][to][20 label scores]; column order in `vocabulary-aliases.json`, key `score_order`, the no-relation column was not stored |
| `margins` | one per link, same order: score of the emitted label minus the best other label |
| `order` | name of the fixed list, arm/stratum |
| `outcome` | provisional, corroborated, pending, dependent or conflict |
| `people` | people of the story in stored order |
| `person` | p0, p1, ...; an integer i in a link means person p<i> |
| `proposal` | suggested answer |
| `queries` | [from, to] positions of Q2 and Q3 |
| `question` | [head, tail] of the story's own question (Q1) |
| `rank` | position in the fixed list from 1; in replies the tier at the time of asking, 0.5 for a proposal; null where the arm has none |
| `relations` | number of relations in the stories of this stratum (01.2T, 01.3)|
| `replica` | replica number of the simulated errors |
| `reply` | first reply of the simulated checker |
| `route` | which list the item came from |
| `same_bits` | a second identical pass gave bit-equal scores |
| `second` | second reply, only when bought |
| `seconds` | wall seconds |
| `start` | first unit of budget of this item |
| `status` | readings: [answer label or null, solver status]; elsewhere the status of a decision or request |
| `step` | position in the log from 1 |
| `story` | story alias, one per story content in all studies |
| `tier` | 2: in the proof and a NO changes the answer; 1: no answer now and a reply gives one; 0: neither |
| `uid` | claim alias (kept field name of the source) |
| `value` | the source record of this story, claim or pair, unchanged apart from aliases |
| `what` | name of the step |

## brain-01.4

Plan and verdict: [record](../records/brain-01.4/README.md).

| File | Rows | Content |
|---|---:|---|
| `design.json` |  | `episodes`: slots, candidate values (`domains`), all worlds (`completions`), first story (`prior`), `menu` and `true_values`. `scenarios`: which cases every arm answered. `seed`: seed of the panel, now closed |
| `readings.jsonl.gz` | 136 | one reading per story with evidence and all label scores |
| `choices.jsonl.gz` | 544 | every possible question for every selector |
| `rivals.jsonl.gz` | 300 | what each question story answers in every world, with proofs |
| `support.jsonl.gz` | 60 | the graph store per branch: admitted, restarted, withdrawn, replayed |
| `scores.jsonl.gz` | 9648 | one row per new question, arm and condition: the main table |

| Field | Meaning |
|---|---|
| `episode` | episode id. An episode has two hidden rule slots and its own stories |
| `case` | story id |
| `role` | `prior` first receipt, `menu` possible question, `slot0` and `slot1` new question that needs that hidden rule, `unaffected` control, `unsupported` question without an answer |
| `length` `people` | relations in the question path, number of people |
| `question` | `[from, to]` |
| `reference` | true answer |
| `emitted` | links read: `source`, `target`, `word`, `margin`, `evidence` |
| `true` | true links |
| `logits` | `[from][to][20 scores]`, columns in `score_order` |
| `arm` | selector that chose the question |
| `donor` | story that could be asked |
| `menu_index` | its place on the menu |
| `selected` `stopped` | chosen, or the selector asked nothing |
| `regime` | `warm`: one earlier receipt. `cold`: none |
| `mode` | which part of the selector decided |
| `alive_before` | worlds (completions of the two slots) still possible before the question |
| `forecasts` | the answer this story would give in every world, and the slots its proof uses |
| `record` | the numbers behind the choice: score, branches per reply, what would be settled |
| `cost` | receipts used |
| `alert` `risk` | a graph alert in this story, and the error rate assumed for it |
| `simulated` | not run through the store |
| `gate` | admission rule: `kit` or the variant `U` |
| `tie_rule` | how ties are broken |
| `donor` | story |
| `completion` `values` | number of the world, and its two values |
| `decision` | answer, status, cost and proof graph (`dag`) in this world, `terms` per label |
| `views` | answers with each slot switched off |
| `costs_agree_between_two_algorithms` | two solvers give the same cost |
| `scope` | name of the text scope |
| `condition` | `warm-clean`: true replies, main condition. `warm-corrupt`: one false reply. `cold-...`: no first receipt. `ceiling`: all hidden rules known. After a slash: a control, for example rules removed on a copy, restored, withdrawn, wrong scope |
| `before` `after` | answer without and with the learned rules |
| `branch` | question asked in this branch (`q0` to `q3`), `none`, or `x` for a false reply |
| `receipts` | checked answers: story, reply, family |
| `alive_after` | worlds left after the reply |
| `rules` `unique` | rules admitted per slot (two sources), and values that are already forced |
| `support_roots` | families behind each value |
| `kinds` | whether a rule was only confirmed or newly settled |
| `conflict` | no world fits all replies |
| `gate_U` | the same for the variant gate |
| `store` | what the store returned at each step |
| `duplicate` `replay` | result of sending the same receipt again, before and after withdrawal |
| `restart_same` `replay_changes_nothing` `withdrawn_equals_prior_state` `unrelated_rule_kept` `wrong_scope_same_as_no_rule` | checks of the store, true means passed |

## brain-01.5

Plan and verdict: [record](../records/brain-01.5/README.md).

| File | Rows | Content |
|---|---:|---|
| `design.json` |  | `episodes`: slots, candidate values (`domains`), all worlds (`completions`), first story (`prior`), `menu` and `true_values`. `scenarios`: which cases every arm answered. `seed`: seed of the panel, now closed |
| `readings.jsonl.gz` | 136 | readings of the 136 episode stories |
| `natural-readings.jsonl.gz` | 452 | readings of 452 long stories for the second question of the study |
| `choices.jsonl.gz` | 256 | every possible question for every selector |
| `rivals.jsonl.gz` | 330 | what each question story answers in every world, with proofs |
| `support.jsonl.gz` | 48 | the repaired store per branch, with withdrawal and late copies |
| `scores.jsonl.gz` | 6912 | one row per new question, arm and condition: the main table |
| `decisions.jsonl.gz` | 576 | the same questions with three ways to treat an old answer |
| `lifecycle-repair.jsonl.gz` | 12 | the twelve failed branches of 01.4: old store code beside repaired code |
| `clashes.jsonl.gz` | 1716 | a rule arrives and changes an answer: both answers, claims that could be checked, results of every policy |
| `challenge-cases.jsonl.gz` | 57 | constructed stories with planted faults |

| Field | Meaning |
|---|---|
| `episode` | episode id. An episode has two hidden rule slots and its own stories |
| `case` | story id |
| `role` | `prior` first receipt, `menu` possible question, `slot0` and `slot1` new question that needs that hidden rule, `unaffected` control, `unsupported` question without an answer |
| `length` `people` | relations in the question path, number of people |
| `question` | `[from, to]` |
| `reference` | true answer |
| `emitted` | links read: `source`, `target`, `word`, `margin`, `evidence` |
| `true` | true links |
| `canonical_root` | family of the story |
| `arm` | selector that chose the question |
| `donor` | story that could be asked |
| `menu_index` | its place on the menu |
| `selected` `stopped` | chosen, or the selector asked nothing |
| `regime` | `warm`: one earlier receipt. `cold`: none |
| `mode` | which part of the selector decided |
| `alive_before` | worlds (completions of the two slots) still possible before the question |
| `forecasts` | the answer this story would give in every world, and the slots its proof uses |
| `record` | the numbers behind the choice: score, branches per reply, what would be settled |
| `cost` | receipts used |
| `alert` `risk` | a graph alert in this story, and the error rate assumed for it |
| `simulated` | not run through the store |
| `donor` | story |
| `completion` `values` | number of the world, and its two values |
| `decision` | answer, status, cost and proof graph (`dag`) in this world, `terms` per label |
| `views` | answers with each slot switched off |
| `arm` | also `q0` to `q3` (ask that story), `none`, `all rules known` |
| `condition` | `accept` the new answer (main), `keep` the old one, `defer` when they differ, `gate U`, `cold`, and the controls `rules removed`, `restored`, `source withdrawn`, `other scope` |
| `evidence_track` | what is unassisted, what is simulated and what is constructed |
| `before` `after` `before_status` `after_status` | answer and solver status without and with the learned rules |
| `state` | digest of the store state that answered |
| `weight` | always 1 here |
| `reader` | reader and training seed |
| `branch` | question asked in this branch, or for the repair file episode and question |
| `decisions` | answer under accept, keep and defer |
| `id` | story id |
| `track` | `natural`: natural readings, a right rule removed and restored. `challenge`: planted faults |
| `slot` | rule slot that was removed |
| `kind` | grade before and after the rule arrives |
| `clash` | two different definite answers compete |
| `old` `new` `old_status` `new_status` `old_cost` `new_cost` | answer, status and proof cost before and after |
| `claims` | links that could be checked: whether true, what a NO leads to, which policies may ask it |
| `alerts` | links with a missing or incompatible inverse |
| `picks` `locked` | link that each policy asks, and the choices locked before scoring |
| `outcomes` | share of right, wrong and deferred per policy and checker (`right`, `five` = 5 % false replies, `flipped` = always false) |
| `label_cost` `rule_side` | notes on the cost and on the support of the rule |
| `category` `fault` `planted` `rule_value` `sexes_withheld` `edges` `true_edges` | constructed case: aim, kind of fault, planted link, rule value in use, forms of people withheld, links with and without the fault |
| `live_before` `live_after_gate` `live_after_withdrawal` `live_after_late_copy` `live_after_alias_removed` `live_after_alias_removed_then_root` `live_after_the_prior_root_goes` `learned_before_gate` `live_records` | number of learned rules (or records) alive at each step |
| `old_code` | the same with the old store code |
| `bound` `unbound_on_opening` `roots_before` `roots_after` | how old records were tied to their families |
| `late_copy` `equals_clean_rebuild` `unrelated_kept` `source_sha256` `note` | reply to a late copy, checks, digest of the stored file, note |
| `receipts` `imported` `withdrawal` `withdrawn_record` `withdrawn_root` `replies_to_late_copies` | checked answers, what the store replied, what was withdrawn and how late copies were treated |
| `states` `store_file_sha256` `target_answers` `other_scope` | state and file digest at each step, answers at each step, answers in another scope |
| `clean_rebuild` `rules_removed_on_copy` `stale_rules_served` `disputed_notes_written` `teacher_attempts` | checks and counts |

## brain-01.6

Plan and verdict: [record](../records/brain-01.6/README.md). `snapshot` is the id of a lesson: a set of receipts and the rules admitted from it.

| File | Rows | Content |
|---|---:|---|
| `design.json` |  | `episodes`: slots, candidate values (`domains`), all worlds (`completions`), first story (`prior`), `menu` and `true_values`. `scenarios`: which cases every arm answered. `seed`: seed of the panel, now closed |
| `readings.jsonl.gz` | 208 | one reading per story |
| `choices.jsonl.gz` | 256 | choice of the first question |
| `rivals.jsonl.gz` | 480 | what each question story answers in every world, with proofs |
| `forecasts.jsonl.gz` | 480 | the same as one flat row per story and world |
| `snapshots.jsonl.gz` | 189 | every pair of receipts that was tried and what the gate admitted |
| `probes.jsonl.gz` | 224 | the checking question per lesson and bank |
| `scores.jsonl.gz` | 1920 | every held-out question before and after every lesson |
| `snapshot-outcomes.jsonl.gz` | 3680 | totals per lesson, bank, checker and way of reading. Exact expectations, so counts can be fractions |
| `support.jsonl.gz` | 16 | the store per branch |
| `search-log.jsonl.gz` | 28 | slot pairs that were tried and left out |
| `index-decisions.jsonl.gz` | 1004 | visible stories: both proofs and all options |
| `index-free.jsonl.gz` | 1004 | the same graded without a check |
| `index-outcomes.jsonl.gz` | 21084 | the same with every action and checker |
| `old-stories-corrected-*.jsonl.gz` | 18308 | the part on old stories after one bug was corrected. Rows marked `superseded` in the other files are the first, wrong version |

| Field | Meaning |
|---|---|
| `episode` | episode id. An episode has two hidden rule slots and its own stories |
| `twin` | id of the pair of episodes that share a slot pair. The pair is the unit of comparison |
| `case` | story id |
| `role` | `prior` first receipt, `menu` possible question, `slot0` and `slot1` new question that needs that hidden rule, `unaffected` control, `unsupported` question without an answer |
| `length` `people` | relations in the question path, number of people |
| `question` | `[from, to]` |
| `reference` | true answer |
| `emitted` | links read: `source`, `target`, `word`, `margin`, `evidence` |
| `true` | true links |
| `canonical_root` | family of the story |
| `shortcuts` | shorter true paths beside the main one |
| `rival_completions_that_change_or_open_it` | worlds in which the answer would change |
| `arm` | selector that chose the question |
| `donor` | story that could be asked |
| `menu_index` | its place on the menu |
| `selected` `stopped` | chosen, or the selector asked nothing |
| `regime` | `warm`: one earlier receipt. `cold`: none |
| `mode` | which part of the selector decided |
| `alive_before` | worlds (completions of the two slots) still possible before the question |
| `forecasts` | the answer this story would give in every world, and the slots its proof uses |
| `record` | the numbers behind the choice: score, branches per reply, what would be settled |
| `cost` | receipts used |
| `alert` `risk` | a graph alert in this story, and the error rate assumed for it |
| `simulated` | not run through the store |
| `donor` | story |
| `completion` `values` | number of the world, and its two values |
| `decision` | answer, status, cost and proof graph (`dag`) in this world, `terms` per label |
| `views` | answers with each slot switched off |
| `slots` | slots on the proof, or for the search log the slot pair |
| `inconsistent_reading` | the links read contradict each other |
| `use` `also_in_the_peer_bank_of` | which bank the story belongs to |
| `id` `snapshot` `condition` | lesson id |
| `attempt` | running number |
| `kind` | `clean`: true receipts. `both, adaptive` and `both, fixed menu`: both receipts from one false world. `prior only`, `donor only`: one false receipt. In score files: how the answer changed |
| `kinds` | all ways in which this lesson came about |
| `world` | number of the false world |
| `receipts` `canonical_roots` `rules` `support` `alive` `conflict` `note` | checked answers, their families, admitted values per slot, families behind them, worlds left, contradiction, note |
| `grade` | grade of the lesson: `right`, `wrong` (every admitted value wrong), `mixed` (one right, one wrong), `stress` (two wrong, 01.8), `no admission` |
| `bank` | stories from which the checking question may come: `fresh`, `leftover`, `peer`, and mixtures (`joint`) |
| `pick` `question` `expected` `answer` `reply` `outcome` | story asked, form of the question, answer the lesson predicts, checked answer, YES or NO, result (`match`, `dispute`, `stop` = no question) |
| `separates` `options` `eligible` `skipped` `size` `donors_read` `without_a_probe` `label_cost` | how many worlds the question separates, all options, counts and lists behind the choice |
| `arm` | way to read the answer in `scores` (`accept`, `keep`, `defer`, `X` = the side whose claims stand alone, `G` = the new answer only if at least 2 shorter), policy in the outcome files (`no check`, `rule: <bank>`, `route`, ...) |
| `readout` | the same five ways, in the outcome files |
| `before` `after` `move` `new_cost` `old_cost` `mirror_warning` `reader` | answers without and with the lesson, change of grade, proof costs, a second view that differs, reader |
| `checker` | `right`, `five` (5 % false), `flipped` (always false), `-` (no check) |
| `checks` `quarantined` | questions asked, share of cases in which the lesson was held back |
| `net` | right minus wrong minus unsupported answers accepted |
| `right>right` `right>wrong` `right>open` `wrong>wrong` `open>right` `open>wrong` `open>open` `unsupported open` `unsupported accept` `exposed right` | number of held-out questions with this change |
| `index` `index_kind` `index_role` `set` `superseded` | visible story, how the lesson changes it, its role, `fresh` or `retrospective` (old story), row replaced by the corrected files |
| `fact` `route` `route_bank_of_3` `rule_first` `study` | link that could be checked, action of each router, all options with both proofs |
| `accept` `keep` `defer` `X` `G` | grade under each way to read |
| `old` `new` `mirror` | answers before and after, and from the reciprocal part of the graph |
| `action` `both_options` `after_no` `disposition` `unchecked` | FACT, RULE or STOP, whether both were possible, answer after a NO, what was done, answer without a check |
| `index_right` `index_wrong` `index_net` `sibling_net` `joint_net` | grades of the visible story, of the held-out questions and of both |
| `branch` `imported` `withdrawn_record` `withdrawn_root` `withdrawal` `replies_to_late_copies` `states` `store_file_sha256` `sibling_answers` `other_scope` `clean_rebuild` `quarantined_on_a_copy` `teacher_attempts` `stale_rules_served` `rules_admitted_again_by_a_new_gate_pass` `tombstone` | store branch: receipts, withdrawal, late copies, state and answers at each step, checks |
| `reason` | why the pair was left out |

## brain-01.7

Plan and verdict: [record](../records/brain-01.7/README.md). `code/` is the code that ran. Run it with `python replay_study.py brain-01.7`.

| File | Rows | Content |
|---|---:|---|
| `data/items.json.gz` |  | stories without text: people, form of each person, question |
| `data/panel.jsonl.gz` | 448 | one reading per story |
| `data/episodes.json` |  | slots, candidate values, first story, menu, unscreened stories |
| `data/siblings.json` |  | the held-out questions of each episode |
| `data/registry.json` |  | family of each story |
| `data/locked.json.gz` |  | everything decided before a reply was opened: forecasts, lessons, questions for every possible reply |
| `data/tables.jsonl.gz` | 5376 | every held-out question under every set of rules that can occur |
| `data/runs.jsonl.gz` | 449 | every lesson as played by every arm |
| `data/lessons.json.gz` |  | one summary per lesson |
| `data/proofs.jsonl.gz` | 103 | links on the cheapest proofs of changed answers |
| `data/jobs.json.gz` |  | jobs for the real store |
| `data/outcome.json.gz` |  | what the store returned at every step |
| `data/metrics.json.gz` |  | all totals |
| `data/checks.json` |  | self checks |
| `data/store-checks.json` |  | store checks |
| `data/vocabulary-aliases.json` |  | alias structure used by the code |
| `data/evaluator/gold.json.gz` |  | true links, answers and slot values |
| `data/evaluator/answers.json.gz` |  | checker reply for every ordered pair of people in the question stories |
| `data/evaluator/search.json` |  | how the panel was drawn |
| `rows/scores.jsonl.gz` | 24960 | one flat row per lesson, arm and held-out question: the easiest table to start with |

| Field | Meaning |
|---|---|
| `episode` | episode id. An episode has two hidden rule slots and its own stories |
| `twin` | id of the pair of episodes that share a slot pair. The pair is the unit of comparison |
| `story fields` | `id`, `edges` (links read), `margins` and `evidence` (one per link, same order) |
| `id` `edges` `margins` `evidence` | see above |
| `case` | held-out question, a story id |
| `rules` | values taught, written `slot=type`, for example `0=T03,1=T08`. Empty: no lesson |
| `answer` `status` `cost` | answer of the solver, its status and the cost of the proof |
| `untouched` | the answer does not depend on the hidden rules |
| `snapshot` `condition` | lesson id |
| `grade` `lesson_grade` `clean` | grade of the lesson: `right`, `wrong` (every admitted value wrong), `mixed` (one right, one wrong), `stress` (two wrong, 01.8), `no admission` |
| `kinds` | how the lesson came about: true receipts, one false receipt, both from one false world |
| `slots` | slots taught |
| `first` `second` | first and second question: `[question id, expected or replied label, ...]` |
| `arms` | state of every arm: worlds `alive`, questions `asked`, `lesson`, `status`, per slot `flags`, repaired value `candidate`, `preview`, `support`, and `served`, the rules it uses in the end |
| `checker` `share` `weight` | reply condition and the probability weight of this history |
| `extended` | a question about other people of a story was needed |
| `on_true_links` `reading_changes_forecast` | forecast with the true links, and whether the reading changes it |
| `arm` | `N` never learned, `U` unchecked, `K` keep old answers, `B` `D` `T` one question and no replacement, `V` two questions and no replacement, `R` relearn from two fresh sources, `H` as R with a hashed second question, `E` take away only the refuted slot, `E+` E with R's replacement, `C` spare question for the untested slot, `Cv` C without replacement. `safe`: answers only if every consistent set of sources agrees |
| `before` `after` | answer without a lesson and with the rules of this arm |
| `reference` `outcome` | true answer and grade |
| `shadow` | not served by the store |
| `end_terms` `on_every_cheapest_proof` `on_some_cheapest_proof` `without_slot` | labels reached with their cost, slots on every or some cheapest proof, answer with one slot switched off |

## brain-01.8

Plan and verdict: [record](../records/brain-01.8/README.md). `code/` is the code that ran. Arms as in 01.7. After the slash in `arm` stands the readout: `A` all links, `B` highest claim per anchor and reader slot, `C` fill missing inverses when the reciprocal part disagrees, `D` = B then C, `S` one pair of people per anchor and slot inside the reader, `F` fill all inverses, `X` do not answer on disagreement, `J` joint choice of both directions, `J0` J without forms, `Q` J only on disagreement.

| File | Rows | Content |
|---|---:|---|
| `data/items.json.gz` |  | stories without text: people, form of each person, question |
| `data/panel.jsonl.gz` | 456 | one reading per story |
| `data/episodes.json` |  | slots, candidate values, first story, menu, unscreened stories |
| `data/siblings.json` |  | the held-out questions of each episode |
| `data/registry.json` |  | family of each story |
| `data/locked.json.gz` |  | everything decided before a reply was opened: forecasts, lessons, questions for every possible reply |
| `data/tables.jsonl.gz` | 6144 | every held-out question under every set of rules that can occur |
| `data/runs.jsonl.gz` | 406 | every lesson as played by every arm |
| `data/proofs.jsonl.gz` | 199 | links on the cheapest proofs of changed answers |
| `data/jobs.json.gz` |  | jobs for the real store |
| `data/outcome.json.gz` |  | what the store returned at every step |
| `data/metrics.json.gz` |  | all totals |
| `data/checks.json` |  | self checks |
| `data/store-checks.json` |  | store checks |
| `data/vocabulary-aliases.json` |  | alias structure used by the code |
| `data/evaluator/gold.json.gz` |  | true links, answers and slot values |
| `data/evaluator/answers.json.gz` |  | checker reply for every ordered pair of people in the question stories |
| `data/evaluator/search.json` |  | how the panel was drawn |
| `rows/scores.jsonl.gz` | 114480 | one flat row per lesson, arm and held-out question: the easiest table to start with |
| `data/histories.jsonl.gz` | 3825 | every combination of wrong checkers |
| `data/pointer.jsonl.gz` | 107 | does disagreement point at misread links, and what would a second reading be worth |
| `data/pointer.json` |  | totals of that question |
| `data/decision.json` |  | the frozen decision rule applied |
| `data/old-story.jsonl.gz` | 1 | one story of 01.7 read again with the new diagnostics |
| `data/end-to-end/*/*.jsonl.gz` | 18534 | the study repeated with other donor readings: `B`, `B-fixed` (same menu), `J` |

| Field | Meaning |
|---|---|
| `episode` | episode id. An episode has two hidden rule slots and its own stories |
| `twin` | id of the pair of episodes that share a slot pair. The pair is the unit of comparison |
| `story fields` | `id`, `edges` (links read), `margins` and `evidence` (one per link, same order) |
| `id` `edges` `margins` `evidence` | see above |
| `case` | held-out question, a story id |
| `rules` | values taught, written `slot=type`, for example `0=T03,1=T08`. Empty: no lesson |
| `answer` `status` `cost` | answer of the solver, its status and the cost of the proof |
| `untouched` | the answer does not depend on the hidden rules |
| `snapshot` `condition` | lesson id |
| `grade` `lesson_grade` `clean` | grade of the lesson: `right`, `wrong` (every admitted value wrong), `mixed` (one right, one wrong), `stress` (two wrong, 01.8), `no admission` |
| `kinds` | how the lesson came about: true receipts, one false receipt, both from one false world |
| `slots` | slots taught |
| `first` `second` | first and second question: `[question id, expected or replied label, ...]` |
| `arms` | state of every arm: worlds `alive`, questions `asked`, `lesson`, `status`, per slot `flags`, repaired value `candidate`, `preview`, `support`, and `served`, the rules it uses in the end |
| `checker` `share` `weight` | reply condition and the probability weight of this history |
| `extended` | a question about other people of a story was needed |
| `on_true_links` `reading_changes_forecast` | forecast with the true links, and whether the reading changes it |
| `arm` | `N` never learned, `U` unchecked, `K` keep old answers, `B` `D` `T` one question and no replacement, `V` two questions and no replacement, `R` relearn from two fresh sources, `H` as R with a hashed second question, `E` take away only the refuted slot, `E+` E with R's replacement, `C` spare question for the untested slot, `Cv` C without replacement. `safe`: answers only if every consistent set of sources agrees |
| `before` `after` | answer without a lesson and with the rules of this arm |
| `reference` `outcome` | true answer and grade |
| `shadow` | not served by the store |
| `end_terms` `on_every_cheapest_proof` `on_some_cheapest_proof` `without_slot` | labels reached with their cost, slots on every or some cheapest proof, answer with one slot switched off |
| `sharp` `hard` | links of readout S, and links when the maximum over mentions is used |
| `scores` | `[from][to][20 scores]`, columns in `score_order` |
| `mentions` | mentions per person |
| `max_diagnostic` | per link: score, runner-up and bound when the maximum over mentions is used |
| `decode_agrees` `rebuilt_error` | rebuilt links equal the original ones, largest numeric difference |
| `by` | answer per readout |
| `hit` | for `A` and `B`: the answer changes when only links whose inverse was read too are used |
| `answers` `before` `after` | answer per readout |
| `route` `screened` `endpoints` `refused_by_G` `serve` | selection route, a screened stress story was used, people asked about, values refused by the commit rule G, rules served per arm |
| `name` `built_from` `replies` `asked` `first_from` `second_from` `first_wrong` `second_wrong` | reply condition, its parts, right or wrong per reply, questions asked, false world behind each reply |
| `flagged` `disputed` `kinds` `derived` `changes_found` `smallest_changes` `smallest_true_fixes` `suppressed_by_B` `wrong_pairs_never_read` `wrong_pairs_with_partner` | the reciprocal part disagrees, disputed pairs of people, why they are disputed, links added by an inverse, smallest link changes that alter the answer, those that are true fixes, false links that B drops, misread pairs |
| `proofs` `served_by` | both proofs, and which lessons and arms serve this view |
| `reread` | simulated perfect second reading: result when the disputed, the weakest, random or all links are read again |

## brain-01.9

Plan and verdict: [record](../records/brain-01.9/README.md). `code/` is the code that ran. A route is a reader and a readout: `21101-B` is the primary one. The large readings are release files, see [RELEASE-ASSETS.md](RELEASE-ASSETS.md).

**Known artefact, kept as it was produced.** In `data/metrics.json.gz`, the secondary contrast `F3 - uniform by family` (mixed histories, independent errors, routes 21101-A, -B and -S) counts a rounding value of -1e-12 as "down". Read its counts as 0 up, 2 down, 9 zero, not 0, 3, 8. The primary contrast is not affected. See the [corrections](../records/brain-01.9/CORRECTIONS-19.md).

| File | Rows | Content |
|---|---:|---|
| `data/episodes.json.gz` |  | 46 episodes: panel (`challenge` or `stream`), slots, values, first story, menu, order of the stream |
| `data/items.json.gz` |  | 3,560 stories without text |
| `data/siblings.json.gz` |  | held-out questions, 48 per episode |
| `data/registry.json.gz` |  | family of each story |
| `data/locked-*.json.gz` |  | complete question trees per route, locked before a reply was opened: forecasts, first question, second for every reply, third for every pair of replies |
| `data/look-ups.json.gz` |  | results of hashes that were taken over private words: lesson ids, drawn endpoints, uniform draws |
| `data/tables-*.jsonl.gz` | 95616 | per reader: every held-out question under every set of rules and six graphs |
| `data/histories-*.jsonl.gz` | 2801 | per route: every lesson history with all arms and reply conditions |
| `data/strata.json` |  | the history chosen per episode and stratum |
| `data/proofs.*.jsonl.gz` | 3498 | proofs of asked questions and held-out questions |
| `data/pairs.*.jsonl.gz` | 46 | exploratory: both questions planned together |
| `data/recheck.jsonl.gz` | 465 | a second look at the weakest link with another reader |
| `data/metrics.json.gz` |  | all totals, contrasts and intervals per route |
| `data/decision.json` |  | the frozen decision |
| `data/explore.json` |  | totals of the planned pair |
| `data/safety.json` |  | totals of the safety arms |
| `data/check-apart.json` |  | stories, families and wordings are separate from training and earlier panels |
| `data/check-numbers.json` |  | same choices after renumbering people |
| `data/check-solver.json` |  | a second solver gives the same answers |
| `data/jobs.json.gz` |  | store jobs |
| `data/outcome.json.gz` |  | what the store returned at every step |
| `data/store-about.json.gz` |  | what each source teaches alone, per job |
| `data/store-checks.json.gz` |  | store against memory |
| `data/vocabulary-aliases.json` |  | alias structure used by the code |
| `data/evaluator/gold.json.gz` |  | true links, answers, relation chains and slot values |
| `data/evaluator/answers.json.gz` |  | per ordered pair of people: `tree` (family tree), `composition` (rules on true links), `text` (stated), `in_tree` |
| `data/evaluator/search.json` |  | how the panels were drawn |

| Field | Meaning |
|---|---|
| `episode` | episode id. An episode has two hidden rule slots and its own stories |
| `twin` | id of the pair of episodes that share a slot pair. The pair is the unit of comparison |
| `case` | held-out question, a story id |
| `rules` | values taught, `slot=type` |
| `by` | answer per graph: `A` all links, `B` highest claim per anchor and slot, `S` one pair of people per anchor and slot. With `2`: only links whose inverse was read too |
| `route` `panel` `pair` | reader and readout, panel, the two slots |
| `snapshot` | lesson id |
| `kinds` `cause` | how the lesson came about, and whether a false receipt or the reader caused the error |
| `grade` `stratum` | grade of the lesson. The three strata are `clean`, `mixed` and `two wrong` |
| `slots` `wrong` | number of slots taught, slots with a wrong value |
| `order` `tiers` `registered` `truthful` `weight` | fixed order in which the history of an episode is chosen, tier of a false pair, entry condition, receipts all true, probability of this history |
| `conditions` | reply condition, then arm, then `{rules served: probability}`. Conditions: `truthful`; `independent` 5 % false replies; `shared` one false world with 5 %; `one false world` always; `term` one fixed wrong label with 5 %; `two` two simulated independent checkers. Arms: as in 01.8, and `W` keep a value only with its own witness, `G` commit rule, `F3` targeted third question, `UNI` uniform third question, `matched` same questions for all arms, `natural` the question flow of 01.8 |
| `counts` | expected questions, third questions, disputes, wrong and unknown replies per condition |
| `transcript` | the questions, replies and states under true replies, with all eligible third questions |
| `question` `kind` `answer` `status` `links` `candidates` `hidden_slots` `under` | proof rows: question asked or held-out question, answer and status, links on the proof, labels reached with cost, hidden slots used, rules in force |
| `asked` `serve` | questions and replies, rules served per arm |
| `check` `disputed` `primary` `world` | result of the second look (which links hold), lesson in dispute, belongs to the main comparison, false world or null for true replies |
| `claims` | release files only: all positive scores `[token, slot, from, to, label, score, ties]` |
| `edges` `sharp` `margins` `evidence` `scores` | release files only: links of A and of S, margins and evidence per link, and `[from][to][20 scores]` with columns in `score_order` |
| `decode_agrees` `rebuilt_error` | release files only: rebuilt links equal the original ones, largest numeric difference |

## parallel-01

Plan and verdict: [record](../records/parallel-01/README.md). Five lanes: `seed`, `v110` (Brain 01.10), `coll`, `scale`, `integ`. Splits: `main`, `dev` and `dev2` (development), `comp` (complementary stratum), `oom` (out of menu), `build` and `valid` (persistent seed), `prev` and `obs` (unselected streams), `mech` (mechanics). A route is a reader and a readout: `21101-B` is the primary one.

**The aliases differ from the other studies.** Every slot-pair block has its own map, so `L05` or `T03` of one block means nothing in another block or in `vocabulary-aliases.json`. The map of a block is in `visible/`, without the rules of its two hidden slots.

The 13 large panels and three empty row files are not here, see [RELEASE-ASSETS.md](RELEASE-ASSETS.md). Without them the replay of this study cannot run.

| File | Rows | Content |
|---|---:|---|
| `*/*/episodes.json`, `items.jsonl.gz`, `registry.json` |  | episodes with their slot pair and donors, stories without text, family of each story |
| `*/*/targets.jsonl.gz` |  | held-out questions with their reference |
| `*/*/visible/*.json` |  | alias map and visible rules of one block |
| `*/*/tables-*.jsonl.gz` |  | every target under every partial set of rules and six graphs |
| `seed/*/locked-*.json.gz`, `receipts-*`, `candidates-*`, `judged-*` |  | locked choices, questions with simulated replies, rules after the gate, whether each rule is right |
| `seed/*/paired-*-X-minus-Y.jsonl.gz` |  | one row per target: answer of arm Y and of arm X. In `coll` the name of the contrast stands there |
| `seed/*/metrics-*.json.gz`, `coll/*/score.json.gz`, `v110/*/score.json.gz` |  | all totals, contrasts and intervals |
| `seed/build` |  | the persistent seed: events, snapshots, cold starts. `supplement/` is the corrected copy, run post hoc |
| `v110/*/cells-*`, `expected-*`, `replies-*` |  | outcome for every pair of simulated source worlds, exact expectations, simulated replies |
| `v110/obs/observed.jsonl.gz` | 23884 | answers of the checkers on an unfiltered stream |
| `coll/*/episodes.jsonl.gz`, `traces.jsonl.gz` |  | every arm per episode; answers that a lesson changed, with their supports |
| `coll/mech/rows.jsonl.gz` | 10200 | one run of one failure type on one case |
| `scale/measured/N-K/rows.jsonl.gz` |  | every change and question at N records in order K |
| `scale/e2e`, `scale/e2e1b`, `scale/explore` |  | reader runs, SUPPLEMENTARY step 1b, EXPLORATORY POST HOC deferred hub changes |
| `integ/*/` |  | one run per folder: steps 1 to 7, stories without text, scored rows. `dev-2` keeps a failed first run beside `dev-2-again-1`. `fixture` is invented and no result |

| Field | Meaning |
|---|---|
| `episode` `block` `case` `id` | episode, slot-pair block (the unit of comparison), held-out question, story |
| `gold` | reference answer, null if the question has none |
| `control` `candidate` | answers of the two arms of a contrast. In `candidates-*` the rules that passed the gate, in `diagnosis-*` the name of the arms |
| `k` `chain` | links on the reference path; where its chain of relations was seen before |
| `forms` `question` | form of the word per person, the two people asked about |
| `by` `rules` `key` | answer per graph as in brain-01.9; rules in force, `slot=type` |
| `arm` `step` `uid` `reply` | arm, number of the question, story asked, simulated reply |
| `right` | per learned value: right or wrong |
| `alive` `calls` `conflict` `fixed` `positive_roots` `unknown` | worlds left by the replies, questions asked, replies contradict each other, values that every remaining world shares, families behind each rule, replies without an answer |
| `misread_links` `proof_links` `used_new_slots` `wrong_values` `cause` `move` `scope` `status` | diagnosis of a harmful move: misread links, links on the proof, learned slots used, wrong learned values, cause, change of grade, question without a reference, status of the answer. In other files `scope` is the evidence store scope |
| `event` `kind` `known` `compatible` `votes` `root` `roots` `rid` `reply_digest` `source_revision` | event of the persistent seed: id, type, reply known, worlds left, rules it supports, family or families, rule, numbered digest, revision. In `v110` `kind` is the stratum, in `scale` the type of row |
| `menu` `index` `agreed` `clash` `counts` `probes` | set of questions, simulated world per checker (0 is the ordinary one), replies on which both agree, definite replies differ, grades and harm per policy, number of questions |
| `policy` `p` `rho` `expected` | repair policy, share of false sources, share of a common source, exact expectations as `[numerator, denominator]`. In `scale` `expected` is the expected status or count |
| `A` `A2` `B` `C` `lesson` `probe` | replies of a checker in every simulated world and the reference, lesson, story asked. In `scale` `B` is the native store, `C` the indexed store and `D` the one with deferred work. `probe` marks a planted extra change there |
| `a` `a2` `b` `c` `c_covers` `family` `length` `question_kind` | answers of the checkers and the reference, reference covers both people, family, length, standard or other question |
| `arms` `guards` `refused` | result per arm; files, network and process calls that the guard refused |
| `plans` `cost` `same_choice` | locked questions per pool and rule, seconds and bytes of the choice, shared and central choice are equal. In `scale` `cost` is the cost of a proof |
| `supports` `falls_with` `calls_by_D` `grade` | families that carry each rule, the answer falls when the first or second origin is withdrawn, questions paid by site D, grade |
| `type` `permutation` `schedule` `deliveries` `asked_during` `outcomes` `failures` `final` `rule0` `rule1` `other` `candidates` `bytes` | mechanics: failure type, number and digest of the order, packets, questions in between, store outcomes, failed expectations, number of the final state, which rules stand at the end, candidates, bytes sent |
| `view` | integration: `candidate` with the lesson, `held` changed answers held back, `refused` without the lesson |
| `edges` `margins` | links of the reading and their margins |
| `claims` `scores` `sharp` `evidence` `decode_agrees` `rebuilt_error` `same_bits` | reading of a story, as in brain-01.9 |
| `n` `batch` `cls` `ops` `first` `changed` `turned` `goals` `logical` `load` `hub` | Scale, one change: number, batch, class of change, store operations, arm that ran first, answers changed, their change of status, stored questions, bytes delivered, load of the host, reaches a hub source |
| `B_ask` `C_ask` `D_ask` `C_derived` `checks_B` `checks_C` | first question after the change, the answer derived again, answers compared |
| `ns` `open_ns` `import_ns` `wall_ns` `first_answer_ns` `B_ns` `C_ns` | times in nanoseconds |
| `goals_b` `goals_c` `native_b` `after_restart` `state` `driver` `reindex` `proofs` | comparison at the end of a batch, state of the store processes, memory of the driver, rebuild of the index, number of proofs |
| `mode` `marks` `marks_before` `during_catch_up` `catch_up` `steps` `questions` `scopes` `when` | deferred hub change: mode, open marks after and before, arrived during a catch-up, cost of the catch-up, its steps, answers compared, scopes, moment of the comparison |
| `item` `count` `characters` `hops` `people` `relation` `records` `equal` `ok` `as_expected` `same_reading` `stores_equal` | reader runs: story, number of stories, length, links, people, relation, records in the store, both arms equal, command succeeded, answer as expected, same reading in both arms, whole scope equal |
| `resting` `items_resting_on_the_rule` `records_added_by_teaching` `records_added_in_all` | answers that rest on the withdrawn rule, records added |
| `sha` `digest` `items_sha256` `panel_sha256` `rules_sha256` `script_sha256` | numbered digests of records (equal numbers mean equal records), digests of the inputs and the script |

## learn01

Plan and verdict: [record](../records/learn01/README.md). Files that begin with `legacy-` are the second panel of 67 old stories.

| File | Rows | Content |
|---|---:|---|
| `answers.jsonl.gz` | 12462 | every decision in every state, with the facts and rules it used |
| `checker.jsonl.gz` | 24 | what the simulated checker knows |
| `choices.jsonl.gz` | 331 | every donor considered: candidate pairs and the pick of each policy |
| `gold.jsonl.gz` | 136 | true links [from, label, to], answer, needed rule |
| `lessons.jsonl.gz` | 24 | what was asked and learned, one row per arm, rule and file |
| `readings.jsonl.gz` | 136 | the stored reading of every story |
| `stories.jsonl.gz` | 136 | stories without text |
| `legacy-answers.jsonl.gz` | 4773 | every decision in every state, with the facts and rules it used |
| `legacy-checker.jsonl.gz` | 24 | what the simulated checker knows |
| `legacy-choices.jsonl.gz` | 191 | every donor considered: candidate pairs and the pick of each policy |
| `legacy-gold.jsonl.gz` | 67 | true links [from, label, to], answer, needed rule |
| `legacy-lessons.jsonl.gz` | 24 | what was asked and learned, one row per arm, rule and file |
| `legacy-readings.jsonl.gz` | 67 | the stored reading of every story |
| `legacy-stories.jsonl.gz` | 67 | stories without text |

| Field | Meaning |
|---|---|
| `affects` | the two people of the open question |
| `already_seen` | already stored |
| `alternatives` | stored alternatives (count) |
| `answer` | the true answer, or the answer given |
| `answers` | number of checked answers used, or the decision on every target as [status, label] |
| `arm` | policy name, see the plan |
| `asked` | number of questions asked, or the list of them |
| `assigned` | lesson assigned by the harness |
| `basis` | basis of the answer |
| `bindings` | links |
| `candidates` | possible pairs, or their number |
| `cases` | bank: number of cases; LEARN01: the occurrences of the pair in the donor |
| `chain_in_training` | the sequence occurs in training |
| `check` | story to check |
| `closure_calls` | solver calls |
| `closure_function` | solver function |
| `confirmed_by` | who accepted the record |
| `conflict` | conflicts |
| `decision` | decision of the request, null here |
| `donor` | donor story |
| `donors_that_could_ask` | donors with an open question |
| `edges` | links [from, label, to] |
| `episodes` | the episodes |
| `error_type` | error type or null |
| `facts` | records the answer used |
| `fallback` | fallback used |
| `file` | source file kind |
| `fingerprint` | alias of the request hash |
| `frequency_journal` | pair by frequency over the journal |
| `frequency_story` | pair by frequency in the story |
| `gender` | form alias `a` or `b` of the made-up person, needed for the inverse label |
| `graph` | pair by the graph's question rule |
| `group` | role of the story: donor, scored, legacy, need, noneed, reverse, trap or scope |
| `head` | from |
| `imported` | stored |
| `k` | number of relations stated in the story |
| `lesson` | admitted rule [first, second, result] or null |
| `missing` | missing links; in LEARN decisions the label pairs that no rule covers |
| `need` | withheld rules that the decision needs |
| `none` | no rule, or share of random questions without a result |
| `ok` | the request succeeded |
| `op` | operation |
| `origin` | who asked |
| `other` | expected share of other rules |
| `pair` | [first, second] label pair |
| `people` | people of the story in stored order |
| `persisted` | written to disk |
| `person` | p0, p1 and so on |
| `plain` | true for the plain table, whose value is [status, label] |
| `predicted_answer` | answer the story would get for each possible label |
| `profile` | run settings |
| `profile_note` | note |
| `proposal` | suggested answer |
| `provider` | reader provider |
| `question` | [head, tail]: what is `tail` to `head` |
| `random` | expected result of a random question |
| `reader` | reader and seed. `gold` means the true links |
| `reading` | links read |
| `reason` | reason text |
| `record` | record alias, or in choices the stored question |
| `reference` | source note of the rule table |
| `relation` | [from, label, to] in facts, else a label |
| `requested` | requested setting |
| `result` | checker's reply or null |
| `right` | the admitted rule or chosen question is the expected one |
| `rivals` | labels compared |
| `rule` | withheld rule as first+second label, or its index in LEARN02-B |
| `rules` | rules the answer used |
| `scope` | name of the scope |
| `score` | score |
| `source` | alias of the story a record comes from |
| `span` | token span |
| `state` | LEARN01: the saved state. LEARN02-B: the selector of the original brief |
| `status` | status of a decision or request |
| `steps_executed` | steps |
| `stored` | result of storing |
| `story` | story alias, one per story content in all studies |
| `tail` | to |
| `target` | the true answer label, null when none exists |
| `task` | task name |
| `taught_by` | source of the rule |
| `threads` | threads |
| `unresolved` | links left open |
| `usable` | reading usable |
| `use` | general rule or reused lesson |
| `used` | used setting or records |
| `v` | format version |
| `value` | the source record, unchanged apart from aliases |
| `via` | warm or single process |
| `withdrawn` | withdrawn records |
| `wording` | wording set |

## learn02

Plan and verdict: [record](../records/learn02/README.md).

| File | Rows | Content |
|---|---:|---|
| `bank-chains.jsonl.gz` | 2885 | bank used only to score admitted rules |
| `bank-pairs.jsonl.gz` | 338 | how often a pair gives each label in the generator's trees |
| `cells.jsonl.gz` | 105 | one row per reader and withheld rule: every arm with its trace, 200 donor orders |
| `checker.jsonl.gz` | 218 | what the simulated checker knows about each donor family |
| `decisions-before.jsonl.gz` | 14700 | decision on every scored story without the rule |
| `gold.jsonl.gz` | 358 | true links [from, label, to], answer, needed rule |
| `journal.jsonl.gz` | 5 | the primary arm repeated through the graph journal |
| `lessons.jsonl.gz` | 1300 | for every rule that any arm admitted: decisions that changed, right or not, bank score |
| `readings.jsonl.gz` | 7160 | links read by 20 checkpoints on every story |
| `stories.jsonl.gz` | 358 | 358 stories without text: 218 donors, 140 scored |

| Field | Meaning |
|---|---|
| `after` | decisions that differ with the rule (journal: all checked decisions) |
| `alive` | rules still possible |
| `answer` | the true answer, or the answer given |
| `answers` | number of checked answers used, or the decision on every target as [status, label] |
| `answers_per_order` | mean number of checked answers |
| `arms` | one record per arm |
| `asks` | donors with a usable question |
| `bank` | score of the rule on other families |
| `before` | decisions without the rule |
| `cases` | bank: number of cases; LEARN01: the occurrences of the pair in the donor |
| `chain_in_training` | the sequence occurs in training |
| `chains` | bank chains |
| `changes` | changes on the bank; the empty key counts no change |
| `donor` | donor story |
| `donors` | how many donors the graph would ask about |
| `edges` | links [from, label, to] |
| `end` | why the search ended: a rule was admitted or the budget was spent |
| `explained` | rules that explain this donor |
| `family` | alias of a family, or all its true relations as {person: {person: label or null}} |
| `frequency` | frequent-pair question |
| `gained` | answers that became correct |
| `gender` | form alias `a` or `b` of the made-up person, needed for the inverse label |
| `group` | role of the story: donor, scored, legacy, need, noneed, reverse, trap or scope |
| `has an answer or a conflict` | donors without need |
| `k` | number of relations stated in the story |
| `lesson` | admitted rule [first, second, result] or null |
| `links` | links [from, label, to] |
| `lost` | correct answers lost |
| `need` | withheld rules that the decision needs |
| `new wrong` | answers that became wrong |
| `no single rule can help` | donors that one rule cannot complete |
| `no word` | pair without a relation word |
| `none` | no rule, or share of random questions without a result |
| `nothing` | no rule admitted |
| `one` | one supporting donor needed |
| `orders` | how often each rule was admitted over 200 donor orders |
| `pair` | [first, second] label pair |
| `people` | people of the story in stored order |
| `permuted_one` | control with permuted answers, one |
| `permuted_two` | control with permuted answers, two |
| `person` | p0, p1 and so on |
| `question` | [head, tail]: what is `tail` to `head` |
| `reader` | reader and seed. `gold` means the true links |
| `right` | the admitted rule or chosen question is the expected one |
| `rule` | withheld rule as first+second label, or its index in LEARN02-B |
| `seen_in` | earlier sets that contain the same relation sequence |
| `story` | story alias, one per story content in all studies |
| `strict_one` | plain intersection, one |
| `strict_two` | plain intersection, two |
| `support` | stories that support the rule, or their number |
| `target` | the true answer label, null when none exists |
| `told` | the rule is given |
| `trace` | one entry per checked answer |
| `trap_for` | rules for which the story is a trap |
| `tree_agrees` | share of bank cases that agree with the rule |
| `truth` | the withheld rule [first, second, result] |
| `two` | two supporting donors needed (primary) |
| `value` | the source record, unchanged apart from aliases |

## learn02b

Plan and verdict: [record](../records/learn02b/README.md). Files that begin with `design-trial-` come from the trial of the panel before the plan was frozen. They are no result.

| File | Rows | Content |
|---|---:|---|
| `bank-chains.jsonl.gz` | 1967 | bank used only to score admitted rules |
| `bank-pairs.jsonl.gz` | 338 | labels each pair gives in the bank |
| `checker.jsonl.gz` | 28 | what the simulated checker knows |
| `episodes.jsonl.gz` | 1020 | every episode: picks, scores and result of every arm |
| `gold.jsonl.gz` | 84 | true links [from, label, to], group, answer |
| `journal.jsonl.gz` | 4 | episodes through the graph journal in separate processes, with checks |
| `menu-stories.jsonl.gz` | 24000 | natural-menu stories as links only; people were numbers already in the source |
| `panel-summary.json` |  | stories read exactly, misread stories, usable questions |
| `panel.json` |  | design of the 60 episodes |
| `readings.jsonl.gz` | 1344 | links read by every checkpoint; -shuffled means its edge weights were shuffled |
| `stories.jsonl.gz` | 84 | 84 stories without text |
| `stream.jsonl.gz` | 48 | requests and answers per mode, in order |
| `design-trial-bank-chains.jsonl.gz` | 1901 | bank used only to score admitted rules |
| `design-trial-bank-pairs.jsonl.gz` | 338 | labels each pair gives in the bank |
| `design-trial-checker.jsonl.gz` | 28 | what the simulated checker knows |
| `design-trial-episodes.jsonl.gz` | 540 | every episode: picks, scores and result of every arm |
| `design-trial-gold.jsonl.gz` | 84 | true links [from, label, to], group, answer |
| `design-trial-journal.jsonl.gz` | 1 | episodes through the graph journal in separate processes, with checks |
| `design-trial-menu-stories.jsonl.gz` | 6000 | natural-menu stories as links only; people were numbers already in the source |
| `design-trial-panel-summary.json` |  | stories read exactly, misread stories, usable questions |
| `design-trial-panel.json` |  | design of the 60 episodes |
| `design-trial-readings.jsonl.gz` | 840 | links read by every checkpoint; -shuffled means its edge weights were shuffled |
| `design-trial-stories.jsonl.gz` | 84 | 84 stories without text |
| `design-trial-stream.jsonl.gz` | 48 | requests and answers per mode, in order |

| Field | Meaning |
|---|---|
| `abstained` | no answer |
| `accepted_after` | answers given after learning |
| `answer` | the true answer, or the answer given |
| `answers` | number of checked answers used, or the decision on every target as [status, label] |
| `answers equal a clean rebuild` | check |
| `arms` | one record per arm |
| `asked` | number of questions asked, or the list of them |
| `blind` | arm: separation without evidence |
| `checks` | journal checks of the episode |
| `correct` | correct answers |
| `episode` | episode number |
| `episodes` | the episodes |
| `equal to the plain list` | check |
| `family` | alias of a family, or all its true relations as {person: {person: label or null}} |
| `freq` | arm: most frequent unknown pair |
| `freq_native` | arm: LEARN01's direct question |
| `gained` | answers that became correct |
| `gender` | form alias `a` or `b` of the made-up person, needed for the inverse label |
| `group` | role of the story: donor, scored, legacy, need, noneed, reverse, trap or scope |
| `groups` | group of each target in order |
| `independent support survives` | a rule with other support survives one withdrawal |
| `k` | number of relations stated in the story |
| `kind` | type of case, episode or menu |
| `lesson` | admitted rule [first, second, result] or null |
| `links` | links [from, label, to] |
| `lost` | correct answers lost |
| `matrix` | counts by group, state before and state after |
| `mode` | memory mode of the stream |
| `narrow` | arm: expected share of rules removed |
| `need abstained abstained` | count by group, state before, state after |
| `need abstained correct` | count by group, state before, state after |
| `need abstained wrong` | count by group, state before, state after |
| `need correct correct` | count by group, state before, state after |
| `need wrong abstained` | count by group, state before, state after |
| `need wrong wrong` | count by group, state before, state after |
| `net` | gained minus lost |
| `newly_wrong` | answers that became wrong |
| `no word` | pair without a relation word |
| `noneed abstained abstained` | count by group, state before, state after |
| `noneed correct correct` | count by group, state before, state after |
| `noneed wrong wrong` | count by group, state before, state after |
| `nothing else changed` | check |
| `pair` | [first, second] label pair |
| `people` | people of the story in stored order |
| `person` | p0, p1 and so on |
| `picks` | donor chosen by every arm |
| `prefix` | running totals after each target |
| `processes` | separate processes used |
| `question` | [head, tail]: what is `tail` to `head` |
| `random` | expected result of a random question |
| `reader` | reader and seed. `gold` means the true links |
| `relations` | links [from, label, to] |
| `requests` | questions asked |
| `requests_on_unsupported` | questions on targets without an answer |
| `reverse abstained abstained` | count by group, state before, state after |
| `reverse correct correct` | count by group, state before, state after |
| `reverse wrong wrong` | count by group, state before, state after |
| `right` | the admitted rule or chosen question is the expected one |
| `rule` | withheld rule as first+second label, or its index in LEARN02-B |
| `rule gone after withdrawal` | check |
| `same question after a restart` | check |
| `scope` | name of the scope |
| `scope abstained abstained` | count by group, state before, state after |
| `scope wrong wrong` | count by group, state before, state after |
| `scores` | score of every donor on the menu |
| `seen_in` | earlier sets that contain the same relation sequence |
| `sequence` | labels along the path |
| `side` | evidence state |
| `stale answer refused` | check |
| `state` | LEARN01: the saved state. LEARN02-B: the selector of the original brief |
| `story` | story alias, one per story content in all studies |
| `target` | the true answer label, null when none exists |
| `told` | the rule is given |
| `trap abstained abstained` | count by group, state before, state after |
| `trap wrong wrong` | count by group, state before, state after |
| `turn` | menu order |
| `unsupported` | targets without a right answer in scope |
| `unsupported_answered` | of these, answered |
| `value` | the source record, unchanged apart from aliases |
| `wants` | donor that settles the episode, null in controls |
| `why` | reason for asking or stopping |
| `wrong` | wrong answers |
| `wrong_after` | wrong answers after learning |
| `zero` | arm without a question |
