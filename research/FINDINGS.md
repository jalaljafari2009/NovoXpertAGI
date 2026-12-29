# What we learned

This page collects the lessons of our own experiments, including the failures and the claims we later corrected. It needs no other page. Each lesson links to the study behind it. State of 29 December 2026.

**The idea being tested.** A program keeps a graph of what it has read and checked. It should notice what is missing, ask one good question, learn a rule from the answer, use it on new cases and take it back when the evidence falls.

**In one paragraph.** On synthetic family stories the parts of this loop work: the graph finds a missing rule, uses it on new families after a restart and withdraws it exactly. Choosing the best question matters less than we expected. The hard part is a wrong lesson. One check that shares the mistake of the first can make repair worse than doing nothing. No learned reader for program code works yet, and nothing has been tested between independent users.

## How to read it

| Word | Meaning here |
|---|---|
| Story, family | A short invented text about relatives, and the invented people in it |
| Rule | How two relations combine, such as "daughter + sister" |
| Reader | The model that turns text into relations. In most studies it is [ERGT](https://github.com/jalaljafari2009/ERGT), with one trained copy |
| Edge weights, geometry | The weighted links that ERGT computes between the words of a text |
| Lesson | One or more rules learned from checked answers. A **mixed** lesson holds a right and a wrong rule |
| Checker | The source that answers a question. In our tests it is **simulated** and usually knows the truth |
| Gate | The test that a rule must pass before it is used |

| How sure | Meaning |
|---|---|
| **Demonstrated** | Shown in an internal test with a plan or an exact check, within the stated scope. Not replicated by anyone outside |
| **Experimental** | Seen once, on few cases, or found after the result was known |
| **Proposed** | An idea that follows from the results and has not been tested on fresh data |
| **Open** | Tested without a decision, or not tested |

**The scope of everything below:** internal tests, synthetic data, mostly one reader, simulated replies. "Demonstrated" never means "proved in practice".

## Reading

| What we found | How sure | Study | What it changed |
|---|---|---|---|
| **Edge weights help the ERGT reader on family stories.** 0.903 right with them, 0.787 when trained without, 0.774 for a Transformer reader with the same solver. The version without edges also differs in one training setting, so the gap is not a pure edge effect | Demonstrated, cause of the full gap Open | [Kinship text](records/kinship-reading/README.md) | Kinship text became the test bed of the brain studies |
| **ERGT is not shown to be the best reader for learning rules.** One Transformer reader with reading targets does as well | Open | [LEARN02](records/learn02/README.md) | We claim an advantage over ERGT without edges only |
| **A missing or incompatible reverse relation marks reading errors.** If A is a parent of B, B must be a child of A. The flag is right in 75 % of cases and finds 65 % of the errors | Demonstrated | [Brain 01.1](records/brain-01.1/README.md) | The flag serves as an alert when questions are chosen |
| **Errors that agree with each other are invisible to that flag.** 164 of 469 false relations were never flagged. A cue in the text found most of the hidden errors, without better answers | Experimental | [Brain 01.1](records/brain-01.1/README.md), [Brain 01.2T](records/brain-01.2T/README.md) | A clean-looking graph does not count as a correct one |
| **Rereading at a doubtful place cleans the graph, not the answers.** 80 stories better, 6 worse, 3 answers gained and 3 lost | Demonstrated | [Brain 01.1](records/brain-01.1/README.md) | Rereading is not the main way to repair |
| **Better ways of picking among the links gave tiny gains.** 3 or 4 wrong answers became right. The cleanest graph gave no better answers | Experimental | [Brain 01.8](records/brain-01.8/README.md) | Brain 01.9 used one of them, fixed beforehand |

## Memory

| What we found | How sure | Study | What it changed |
|---|---|---|---|
| **Changing the geometry is not the same as changing a decision.** New evidence moved stored edge weights in 30 of 30 cases and no answer | Demonstrated for one reader | [Persistent geometry](records/persistent-geometry/README.md) | We score answers and never only visible changes |
| **Stored events bring knowledge back, stored fields do not.** 12 of 12 against 0 of 12 | Demonstrated on 12 cases | [Persistent geometry](records/persistent-geometry/README.md) | Knowledge lives in a journal of events, rules and sources beside the reader |
| **A remembered edge weight repaired no reading.** 3 cases exposed, 0 repaired | Demonstrated on a tiny panel | [Brain 01.1](records/brain-01.1/README.md) | No learning inside the weights. It stays an open research question |
| **Learned rules survive a restart, and removing them restores the old answers.** Exact in all checks | Demonstrated | [LEARN01](records/learn01/README.md), [LEARN02-B](records/learn02b/README.md), [Brain 01.4](records/brain-01.4/README.md) | Restart and withdrawal are part of every later test |
| **Memory reduces questions: 8 instead of 53.** Any cache would do that | Demonstrated, but expected | [LEARN02-B](records/learn02b/README.md) | Not counted as evidence for the graph |
| **A plain table or list decides equally well.** The graph adds origin, scope and withdrawal, not accuracy | Demonstrated in these tests | [LEARN01](records/learn01/README.md), [LEARN02](records/learn02/README.md) | A simple baseline belongs in every study |

## Questions

| What we found | How sure | Study | What it changed |
|---|---|---|---|
| **Choosing which missing rule to ask for was not better than a simple rule.** 30 of 71 against 37 for frequency, later 5 of 8 rules where 7 were needed | Demonstrated failure | [LEARN01](records/learn01/README.md), [LEARN02-B](records/learn02b/README.md) | We measure how much room a clever choice has before we test one |
| **When questions are few, ask where the decision depends on the answer.** 12 stories better and 1 worse than asking about whatever looks suspicious. More wrong relations stay in the graph | Demonstrated, not promoted | [Brain 01.2T](records/brain-01.2T/README.md) | The method stays off by default |
| **A simple list does nearly the same.** Asking about suspicious claims inside the proof of the answer matches the tracing method | Open | [Brain 01.3](records/brain-01.3/README.md) | Tracing gets no credit of its own |
| **A free step can replace questions.** Filling in exact reverse relations explains much of the gain at large budgets | Experimental | [Brain 01.2T](records/brain-01.2T/README.md) | Free steps must be compared before questions are paid for |
| **Neither a fixed reserve of checks for later nor paying for every important check twice was worth it** | Demonstrated at these budgets | [Brain 01.3](records/brain-01.3/README.md) | Check again only when a reply contradicts the history (Proposed) |
| **The first question often tests the rule that is already right.** In 8 of 10 mixed lessons, so the wrong one stayed | Demonstrated | [Brain 01.8](records/brain-01.8/README.md) | Brain 01.9 put coverage of untested rules first. The first question then exposed the wrong rule in 12 of 17, against 10 with the old order |
| **A third question is rarely available.** 2 of 17 cases. Whether choosing it well helps is unknown | Open | [Brain 01.9](records/brain-01.9/README.md) | A power check belongs before the freeze |
| **Planning two questions as a pair was not shown to beat planning them one by one.** +0.0321 points per target, but the interval over hidden rules is -0.0010 to +0.0759, and 10 answers got worse | Open, feasibility only | [Parallel-01](records/parallel-01/README.md) | The simpler choice stays |

## Rules and transfer

| What we found | How sure | Study | What it changed |
|---|---|---|---|
| **Several checked answers with elimination find a missing rule.** 4 of 4 rules, 84 of 86 decisions gained, 1 of 560 newly wrong | Demonstrated, one missing rule and a perfect checker | [LEARN02](records/learn02/README.md) | Replaced trusting a single answer |
| **One chosen question can help other families after a restart, without the teacher.** Net gain 40 of a possible 58, then 38 of 63 on a second panel | Demonstrated on chosen episodes with supplied candidates | [Brain 01.4](records/brain-01.4/README.md), [01.5](records/brain-01.5/README.md) | Answers after the restart became the main measure |
| **A right rule can break a right answer.** It can open a shorter proof through a misread link that did no harm before | Demonstrated on few cases | [Brain 01.4](records/brain-01.4/README.md) | A disagreement between proofs is treated as a signal to check |
| **Rules from a single source fail badly if the reply is false.** All 10 were wrong. A gate that asks for two sources stopped them | Demonstrated in simulation | [Brain 01.4](records/brain-01.4/README.md) | Two different families are needed before a rule is used |
| **A learner that picks its first story learns more often.** 13 of 24 streams against 5 | Experimental | [Brain 01.9](records/brain-01.9/README.md) | Proposed for the next plan |
| **Two checked questions raised the score on unseen families.** +0.1280 points per target against no lesson, with 2 harmful moves | Experimental, feasibility only, simulated replies | [Parallel-01](records/parallel-01/README.md) | Each harmful move still blocks deployment |
| **A stored lesson can answer differently after a restart.** 4 of 144 answers differed from the solver, because a second program added a rule key that the table lacks | Demonstrated failure. A corrected copy, run afterwards, gave 0 | [Parallel-01](records/parallel-01/README.md) | A cold start is compared with the solver answer by answer |
| **A lesson found by its structure can cross domains, one found by shared words does not.** Mostly it prevents wrong answers and adds few right ones | Experimental | [Test 2](records/kinship-reading/README.md) | Rules are stored with structure and conditions |

## Challenge and repair

| What we found | How sure | Study | What it changed |
|---|---|---|---|
| **When a rule contradicts an old answer, ask once and otherwise keep the old answer.** 18.5 of 25 right, against 13 for always keeping and 11 for always accepting | Experimental, few stories | [Brain 01.5](records/brain-01.5/README.md) | Became the policy to test |
| **Checking facts cannot expose a wrong rule when the facts are right** | Demonstrated on 6 built cases | [Brain 01.5](records/brain-01.5/README.md) | Questions about the rule itself, on another family |
| **One question about the rule limits the damage of a wrong lesson.** Right minus wrong 22 without it, 61 with it, 86 if the lesson had never been learned | Demonstrated, direction largely built in | [Brain 01.6](records/brain-01.6/README.md) | A lesson can be challenged after it was accepted |
| **"Yes" vouches only for the rule that the question could expose** | Demonstrated | [Brain 01.6](records/brain-01.6/README.md) | Each question records what it can test |
| **A "no" must be stored.** Otherwise the gate accepts the rejected rule again, 16 of 16 times | Demonstrated, follows from the design | [Brain 01.6](records/brain-01.6/README.md) | A refutation is kept as evidence |
| **Half a lesson can be relearned from two fresh families.** All 4 pairs gained, but two new wrong answers appeared and the rule allowed none | Demonstrated gain, expansion refused | [Brain 01.7](records/brain-01.7/README.md) | Repair stayed experimental |
| **"Not refuted" is no evidence.** Keeping such a rule wins with one wrong rule and loses with two | Demonstrated in two studies | [Brain 01.8](records/brain-01.8/README.md), [01.9](records/brain-01.9/README.md) | No promotion. It depends on how often both rules are wrong, which is unknown |
| **Repair helps while replies are true.** Wrong answers on mixed lessons fell from 116 to 20 | Demonstrated as a secondary result | [Brain 01.9](records/brain-01.9/README.md) | Repair is worth keeping in the design |
| **Two families are not two checkers.** If one wrong source gives every reply, repair damages good lessons | Demonstrated in simulation | [Brain 01.7](records/brain-01.7/README.md), [01.9](records/brain-01.9/README.md) | A lasting change needs two **independent** origins of checking. We have one, so deployment is blocked |
| **A simulated second checker mostly shows its own assumption.** The harm it avoided was 93 to 98 % of the most that the model allows | Feasibility only | [Parallel-01, Brain 01.10](records/parallel-01/README.md) | Only checkers that were really built apart can settle this |

## Storage and withdrawal

| What we found | How sure | Study | What it changed |
|---|---|---|---|
| **Withdrawing a record by its name is not enough.** A copy under another name kept the rule alive in 12 of 12 cases | Demonstrated | [Brain 01.4](records/brain-01.4/README.md) | Rules rest on origins, not on names |
| **Withdrawing by origin works.** On the same stored bytes 16 of 16 rules survived before and 0 of 16 after | Demonstrated | [Brain 01.5](records/brain-01.5/README.md) | The "withdraw by origin" change to `core/orchestration/world.py` |
| **A lesson can be held under challenge without being overwritten.** 77 held, 0 overwritten with a false checker. It answers less meanwhile | Demonstrated in simulation | [Brain 01.9](records/brain-01.9/README.md) | A challenged lesson keeps a protected copy |
| **A source that pretends to be two is not detected** | Open | [Brain 01.5](records/brain-01.5/README.md) | Who may register a source is an open design question |
| **A flat table keeps answers whose support is gone.** 342 after a late withdrawal, against 0 in the graph. 336 of them were still true, 5 were wrong and 1 answered a question without an answer. The graph removed missing support, not 342 errors | Demonstrated in simulation | [Parallel-01](records/parallel-01/README.md) | A lesson travels with its origins, never as a bare value |
| **Withdrawing the check behind a taught rule left its answers in place.** 3 of 3, at three sizes | Demonstrated defect, fixed later in `main` by [pull request 45](https://github.com/jalaljafari2009/NovoXpertAGI/pull/45) | [Parallel-01](records/parallel-01/README.md) | Each teaching now has its own origin |

## Cost

| What we found | How sure | Study | What it changed |
|---|---|---|---|
| **One speed method gives the same output in 34 to 41 % less model time** on long inputs. Short inputs and family stories gain nothing | Demonstrated on one machine | [Engine optimization](records/engine-optimization/README.md) | Adopted, with a visible counter that proves it ran |
| **Reading long inputs in regions saves memory:** 276 instead of 785 MiB. Short inputs get slower | Experimental | [Persistent geometry](records/persistent-geometry/README.md) | Not in the application |
| **Reusing work between requests did not pay** | Demonstrated on three edits | [Earlier pilots](records/engine-optimization/EARLIER-PILOTS.md) | Rejected |
| **A measured gain does not reach a user by itself.** An audit found that no ordinary command used any of it | Demonstrated by inspection | [Reader in the application](records/reader-integration/README.md) | Commands were connected, and each result says which engine and method ran |
| **An index keeps ordinary work fast at 100,000 records.** 95 % of local changes took at most 138 ms and of repeated questions 16 ms. A change to a source that most rules rest on took about 8 s and held the write lock | Demonstrated on one machine, mostly generated records | [Parallel-01, Scale 01](records/parallel-01/README.md) | Not in the application yet. Deferred updates move the work and do not save it |
| **Savings of tokens or money** | Open | [Status page](../docs/STATUS.md) | No such claim is made |

## Sharing between users

| What we found | How sure | Study | What it changed |
|---|---|---|---|
| **Sharing skills helps and hurts at the same time.** Six shared skills gained 85 solutions and lost 31 on 364 invented tasks. The interval for the net effect includes zero | Experimental | [Strategy replay](experiments/skill-transfer/lab/STRATEGY_REPLAY.md) | Losses are reported beside gains, and a recipient may decline a lesson |
| **A verified failure in one workspace can prompt a useful check in another,** and the withdrawal arrives | Demonstrated in fixtures by one author | [Transfer 01](records/code-readers/transfer-01/README.md) | Lessons travel as data with their conditions |
| **The content of that lesson was a template.** Experience decided that it was sent, not what it said | Demonstrated limit | [Transfer 01](records/code-readers/transfer-01/README.md) | Not called learning |
| **Knowing which fact is missing does not supply it.** The product correctly refused to act | Demonstrated in fixtures | [Live Fact 01](records/code-readers/live-fact-01/README.md) | Refusing is a valid outcome |
| **Shared lessons were not shown to be as good as own learning.** The mean difference is +0.0004, but its interval, -0.0373 to +0.0369, is wider than the margin of 0.03. 139 right answers became open | Open. Four processes on one computer, one simulated source | [Parallel-01, Collective 01](records/parallel-01/README.md) | No claim that sharing helps |
| **Exchange between two independent users** | Open | [Reader in the application](records/reader-integration/README.md) | The next human pilot |

## Code readers

| What we found | How sure | Study | What it changed |
|---|---|---|---|
| **No learned reader for program code works yet.** Several could not read forms they had not seen | Demonstrated failure | [Overview](records/code-readers/README.md), [XR Round 01](records/code-readers/xr-round-01/README.md) | Code is read by an ordinary parser |
| **A perfect score on familiar forms hid a missing ability.** The reader got 24 of 24, then followed one operator and ignored `else`. Its training rows had no `else` | Demonstrated | [XR Head 01](records/code-readers/xr-head-01/README.md), [AI Review 01](records/code-readers/ai-review-01/README.md) | Tests need balanced cases that differ in one point |
| **Our own test leaked the answer.** The distance between two words, modulo 6, gave every label away | Demonstrated | [Branch Reader 01](records/code-readers/branch-reader-01/README.md) | Simple cues are tested before training |
| **Without the shortcuts the reader learned the condition and not the branch** at our training budget | Demonstrated at this budget | [Branch Reader 03](records/code-readers/branch-reader-03/README.md) | This design was stopped. Whether edges help on code is Open |
| **Edges beat word order on code at unseen distances,** in a test with leaks | Experimental | [Branch Reader 01](records/code-readers/branch-reader-01/README.md) | Not used as evidence for understanding |
| **Real teacher code gave no usable knowledge.** 12 rows, 0 admitted events. One trivial cue matches 219 of 220 pairs in the corpus | Demonstrated on a small sample | [Seed Brain 01](records/code-readers/seed-brain-01/README.md), [03](records/code-readers/seed-brain-03/README.md) | No training on that corpus |
| **An ordinary parser reads 199 of 200 real functions,** where our narrow profile reads none | Demonstrated. It is not ERGT and follows values, not behaviour | [XR Round 01](records/code-readers/xr-round-01/README.md) | A learned code reader has to beat it |

## What we corrected

| First belief | Correction | Where |
|---|---|---|
| Branch Reader 01 suggested that the reader follows control scope | Position and distance gave the label away, and every arm failed the decoys. The claim is withdrawn | [Branch Reader 01](records/code-readers/branch-reader-01/README.md), then [02](records/code-readers/branch-reader-02/README.md) and [03](records/code-readers/branch-reader-03/README.md) |
| The readout of XR Head 01 had solved the condition effect | It follows the operator alone once both branches occur | [AI Review 01](records/code-readers/ai-review-01/README.md) |
| Seed Brain 02 found usable balanced material | No row and only one group hold both kinds of update, and a trivial cue fits almost all pairs | [Seed Brain 03](records/code-readers/seed-brain-03/README.md) |
| Six of six stories showed the graph learning a fact | Each story was taught its own answer. It shows storage only. LEARN01 made the real test and was partial | [Reader in the application](records/reader-integration/README.md), [LEARN01](records/learn01/README.md) |
| In an early loop the graph chose its own check | A fixed script chose it | [Reader in the application](records/reader-integration/README.md) |
| Question scores for later answers in Brain 01.3 | They were read at the wrong positions. Both versions are kept | [Brain 01.3](records/brain-01.3/README.md) |
| Withdrawal was exact in every early test | Those tests had no renamed copy. With one, the rule survived | [Brain 01.4](records/brain-01.4/README.md), repaired in [01.5](records/brain-01.5/README.md) |
| Two readouts in Brain 01.8 lost no right answer | One case contradicts that | [Corrections of 01.8](records/brain-01.8/corrections/README.md) |
| Brain 01.9 was a clear negative result | Too few cases could differ, so it is uninformative | [Corrections of 01.9](records/brain-01.9/CORRECTIONS-19.md) |
| In LEARN02-B one seed trained without edges had a net gain of 120 | The rows give 132. The note had also subtracted 12 new wrong answers. No verdict changes | [LEARN02-B](records/learn02b/README.md) |
| A rebuild takes 3.5 to 5 times as long as an update | The raw file gives 3.7 to 6.1 | [Persistent geometry](records/persistent-geometry/README.md) |
| Withdrawing evidence restored the old geometry exactly in 10 of 10 cases | The script compared a stored value and did not run the reader again. Undoing an edit of the text was measured, 5 of 5. The article still says that the change was reversed after withdrawal ("Persistent knowledge" and "Research record"). Read it with this limit until the next edition | [Persistent geometry](records/persistent-geometry/README.md) |
| The report of Parallel-01 counted 0 unsupported answers in the graph by comparing the graph with itself, so that zero was automatic | A comparison with the answers of a brain without any lesson also gives 0, and 342 for the flat table. [check_data.py](data/check_data.py) recomputes both | [Parallel-01](records/parallel-01/README.md) |

## How we work now

These habits came from the failures above.

1. Write the question, the score and the stop rule before the test set exists.
2. Check first whether the test can show a difference at all, and whether a trivial cue solves it.
3. Compare with a table, a frequency rule, a parser and a random choice.
4. Count wrong answers and refusals as well as right ones.
5. Say who supplied each step: the reader, the graph, a script or a person.
6. Never use a test set again after its answers were seen. The list is in [CLOSED-PANELS.md](records/CLOSED-PANELS.md).
7. Keep the wrong version beside the corrected one.

## The most useful next tests

- **A second, truly independent checker.** The largest known harm depends on it.
- **Two independent people** who exchange, test and withdraw one lesson.
- **More than one trained reader** as the main reader of a study.
- **A replication by someone else.** The [records](records/README.md) hold the plans and code, and [DATA.md](records/DATA.md) says where the rows are.
