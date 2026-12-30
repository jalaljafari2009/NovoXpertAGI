# Evidence-gated readings and value flow

[Exchange boundary](README.md) · [ReaderPort](reader-port.md) · [Design 3.0](../V3.md) · [Status](../STATUS.md)

**A reading of code is a claim. These modules decide what may depend on it.** They run offline with the standard library. The [reader bridge](../../adapters/readers/world_bridge.py) calls the admission check. The CLI has no code task, and the editor and the design 3.0 service do not call these modules yet.

| Module | Purpose |
|---|---|
| [profile.py](../../core/orchestration/profile.py) | Check one reading of a "keep one record per key" function (`py.keyed_filter/2`) and give it a status |
| [keyed_filter.py](../../adapters/readers/keyed_filter.py) | A parser reader for that profile, and a syntax check for one assertion at a time |
| [lesson.py](../../core/orchestration/lesson.py) | Validate a lesson that is pure data and apply it to the recipient's own event and facts |
| [flow.py](../../adapters/readers/flow.py) | Relate definitions and uses of values in one Python function (`py.flow/1`) |
| [flow_check.py](../../scripts/flow_check.py) | Compare the flow reader with CPython bytecode |

**Neither reader is ERGT.** Both are ordinary, non-learned programs over Python's `ast` module and report the provider `ast-baseline`. No ERGT reader for code exists. The `pure` and `hybrid` routes in `profile.py` are reserved for one. Without it they give `unavailable`.

## Status of a reading

| Status | Meaning | May be used |
|---|---|---|
| `admitted` | Syntax confirms every assertion, and the lifetime of the state and the input order are known | Yes |
| `unresolved` | Well formed, but something is not established or the reader reported alternatives | Only with independent evidence attached |
| `disputed` | Syntax or observed behaviour contradicts the reading | No |
| `rejected` | Malformed: wrong source, span, vocabulary or structure | No |
| `unavailable` | The reader gave no reading. The reason is kept | No |

The syntax check answers `confirmed`, `contradicted` or `silent` for each assertion. `silent` means that syntax does not settle it. It is neither support nor a veto.

Evidence is a set of input rows with the indices that were kept. It must come from a listed origin, match the region and separate the stated rule from its nearest rivals. Weak or malformed evidence changes nothing. Where syntax does not establish how long the state lives, the evidence must also show two calls in a row (`repeat`). Where syntax does not confirm that the named fields are the whole key, it must list every column of a row (`row_fields`), and the cases must vary the others. Contrary evidence can dispute an admitted reading too. The code checks the name of the origin, not whether that process was really independent. An unresolved reading keeps its status after support, so the missing syntax proof stays visible.

## Admission in the world journal

`store_reading` checks every code reading, that is every task whose name starts with `py.` or `python_`, and stores the outcome as one `decision` record. Each relation of the reading names that record.

- All relations are stored and stay visible as proposals, whatever the outcome.
- `relations(...)` returns them as support only while the reading may be used according to the table above, and only after an independent confirmation. A confirmation does not replace admission.
- `store_reading(..., evidence=...)` attaches behaviour evidence. It adds a revision. A dispute stays, and reading again does not remove it.
- `py.flow/1` and `python_duplicate_filter` have no admission check. Their readings are stored as `unresolved` with the reason `no_admission_step` and never support a decision.
- Kinship and A3 readings get no such record and behave as before.

## Withdrawal by origin

A plain record is withdrawn by its name. If the same receipt was stored a second time under another name, the copy stays, and so does every rule that rests on it. [world.py](../../core/orchestration/world.py) can now bind a record to the origins it rests on:

| Record | Bound with | Falls when |
|---|---|---|
| Original observation | `root`, one canonical origin named by trusted local provenance | It is withdrawn, or its root is revoked |
| Copy or other derivative | `upstream`, the records it was made from, in the same scope | One of the roots it inherits is revoked, taken back by all its suppliers, or replaced. It [waits](#made-from-a-record-that-was-taken-back) when one of these records is itself taken back |
| Lesson | `clauses`, complete sets of roots, each at least as large as `quorum` | No complete set is left |

- `admit_evidence` stores a record with its origins. `bind` adds them to an older record once. A binding never changes.
- `withdraw` on an original observation revokes its root for good in that scope. A bound copy that arrives later gets the outcome `revoked` and supports nothing. `remove_alias` deletes one name and leaves the source. If that was its last name, an observation made from this source alone goes on counting, and what was made from it and others counts only beside such a record. `withdraw` and `revoke_root` also work before anything has arrived. What arrives after its withdrawal is stored, gets the outcome `withdrawn` and never counts. `evidence` lists active, disputed, revoked and unbound records, and what is [on hold](#copies-on-hold).
- A record that names an unknown source waits in quarantine and is admitted when the source arrives. Two different payloads of one root are disputed and support nothing.
- **Two contents under one record name** and revision are a conflict, whether they came before or after their source. The record is `disputed` until a new revision replaces it, and `project` lists it in `conflicts`. Which content is shown depends on the order, and of the others the journal keeps only the digest. What was made from such a record goes on counting. **Known limit:** if the contents were made from different sources, only those of the one that came first are kept. What happens when one of these sources falls then depends on the order.

**File format.** A journal without bindings keeps schema `novoxpert.world.v1` and projects as before. The first binding or root revocation makes it `novoxpert.world.v2`. Older code refuses that file, because it would ignore the revocations.

### Who may withdraw

A record can name its `supplier` in its provenance. The local program that admits the record sets it, never the sender. The name of the store then carries the same name after its first colon, for example `reader:dana`. Otherwise `admit` and `admit_evidence` raise `StoreRefused` with the `reason` `store_without_supplier_name`, and nothing is stored. So nobody can contradict or replace the record of somebody else. `withdraw`, `remove_alias` and `revoke_root` take the caller as `by`:

| Caller | May withdraw |
|---|---|
| No `by`: the local owner | Anything in the own journal. The [commands](reader-port.md#confirm-teach-ask-and-withdraw) call it this way, and their `--by` is only a recorded name. Only [`receive`](shared-rule.md) passes the name of a participant, the one given with `--from` |
| `by="name"`: a participant, even if the name equals the owner's | Only what this participant supplied |

- **Result.** A participant gets a `TakenBack` with the status `withdrawn`, or `waiting` when nothing has arrived yet. `still_supplied_by` names everybody else behind the same origin. `None` stands for a record without a supplier.
- **Refusal.** If only others supplied the target, the call raises `WithdrawalRefused`. The attempt is noted in `quarantine`, and nothing of theirs changes.
- **Order.** Each withdrawal is remembered for the participant that sent it, also after a refusal and before the source arrives. The same messages therefore give the same state in every order. What arrives after its own withdrawal gets the outcome `withdrawn`.
- **Copies.** An origin counts while one supplier stands behind it. Several suppliers of one origin are still one origin, so a copy does not help to confirm a rule. Only the original says that an origin is there and what it contains. What was made from it, such as a relation that a reader found in it, says neither. It falls with the origin, whoever made it, also when the supplier replaces the source by a revision with another origin. If the origin stays and its text is corrected, what was made from the old text is shown as `disputed` and not used. A record made from several origins does not keep their texts, so there the old text is not noticed. The local owner can withdraw the whole origin.
- **Files.** Records from before name no supplier, so only the local owner can withdraw them. The first withdrawal by a participant, also a refused one, makes the file `novoxpert.world.v3`. Older code refuses it.

**What this protects against:** a participant that asks to remove what another one supplied, when the receiving program passes the right name.

**What it does not protect against:** a false name, because a name is not a proof of identity; a program that leaves out `by`; a person who opens the file directly; and somebody who keeps an origin alive with a copy under the same root. That way stays open on purpose: `still_supplied_by` shows it, and the owner can withdraw the whole origin. A copy under a new root is [on hold](#copies-on-hold). A program that leaves out the `supplier` speaks for the owner, also in the store of a participant. The name of the store is checked only when something is stored. A journal from before is read as it is, and if two participants shared a store there, the state still depends on who came first. [exchange.py](../../core/orchestration/exchange.py) keeps its own table and compares the publisher itself.

```sh
python -B -m unittest discover -s tests/integration -p test_withdrawal_authority.py
```

### Made from a record that was taken back

Alice sends a story. Dana reads a relation in it, and Ben makes a record of his own from Dana's reading. Then Dana takes her reading back, because she misread the story. The story still stands, but Ben's record rests on a misreading. So it does not count any more. It is not deleted: it is on hold, and `project` shows why:

```json
{"state": "on_hold", "reason": "made from a record that was taken back",
 "made_from": [{"record": "[\"local-owner\",\"reader:dana\",...]", "taken_back_by": ["dana"]}]}
```

- **It counts again** while another record that stands says the same about the same origins, for example because Ben reads the story himself or Eve reads it as Dana did. "The same" means an equal payload and equal origins. Only a record that `project` shows as `supported` can do this: no proposal, no disputed record, and none whose name was removed. If [two contents](#withdrawal-by-origin) came under the name of the record that was taken back, nothing says the same as it, because nobody knows which one was used. Records that support each other in a circle do not count for this.
- **Everything further on waits too:** what was made from Ben's record, and from that. Each names the record at the beginning.
- **Who took it back** does not matter. `null` stands for the local owner. `remove_alias` takes only a name and has no such effect.
- **Your own records too.** Otherwise a participant's withdrawal never puts on hold what the owner of the journal supplied. Here it can, if the owner's record was made from the participant's reading: the owner chose to build on it. The way out: the owner reads the source and stores the same statement as a record of their own. If it says what the participant's reading said, the record that waits counts again.
- **An original is different.** What was made from it stands while anybody stands behind its origin, see [who may withdraw](#who-may-withdraw).
- **`release` does not apply.** It is about two sources that are equal, and here a record is wrong. [`ask`](reader-port.md#a-copy-of-a-withdrawn-story) lists such a record in `on_hold` with the reason.
- **Order and files.** The same messages give the same state in every order. The file becomes `novoxpert.world.v5` as soon as something in it was made from a record that was taken back, also while another record still supports it. That one can fall later, and older code does not know what depends on it. So older code refuses the file. A record stored by an older program does not say what it was made from, so it stays as it was.
- **Known limit.** The search for the records at the beginning starts once for each record that was taken back. So many of them above one long chain cost their product: 100 above a chain of 1,000 records took 0.16 s for one reading, and one took 0.04 s.

```sh
python -B -m unittest discover -s tests/integration -p test_made_from_taken_back.py
```

### Copies on hold

A withdrawn source must not come back under another name. An origin whose content equals that of a withdrawn origin of the same scope is **on hold**: its records stay visible with the state `on_hold`, and no answer and no rule rests on them. A rule that has another complete support set still counts.

**Equal content** means an equal `content` digest. The program that admits a record chooses what goes in:

| Record | What is compared |
|---|---|
| Story | The text without its name. How many spaces or line breaks stand between two words does not count. Whether there is one does: "north side" and "northside" are two texts. Programs use `admit_story` in [origins.py](../../adapters/readers/origins.py) |
| Teaching, challenge | Person, rule and the origin it rests on. The note is not compared |
| Any other record | `content` if it is given, otherwise the whole payload |

Pass the whole evidence as `content` and not only its verdict. Two independent checks that both store just `"passed"` have equal content, so withdrawing one would hold the other.

**Who withdrew decides what is held:**

| Who withdrew | What is held |
|---|---|
| The local owner | Every other origin with equal content |
| A participant | Equal content that participants supplied, never what the owner supplied. A record without a supplier belongs to the owner |

- **Order.** The hold is worked out from the stored records when they are read. The same messages give the same state in every order and after a restart. `admit_evidence` returns `on_hold` when the copy arrives after the withdrawal.
- **Cause.** `evidence(...)["held"]` maps each origin on hold to the withdrawn origins it equals and to who withdrew them. `None` stands for the local owner.
- **Release.** Two people can really hold the same document. `release_root(owner, scope, root, reason, released_by=...)` lets one origin count again, also before it arrives, and everything that rests on it returns. This is a decision of the owner, so it takes no `by`. `evidence(...)["released"]` shows who released it and why. A release holds against further copies, covers no other origin, and loses against a withdrawal of the origin itself.
- **Not a copy.** The supplier who took a source back may supply it again as a new revision under the same name. Therefore a person can teach a rule again after `withdraw --rule`. A new revision does not undo a withdrawal by the owner.
- **Files.** The first hold or release makes the file `novoxpert.world.v4`. Older code refuses it, because it would count the copy. A file from before is read with the hold and marked at the next write.

**The price.** The store cannot know who copied from whom. Mallory can copy a story of Alice under a new root and withdraw the copy, and then the story of Alice is on hold. In the test, with invented participants, Mallory does this to eight stories of Alice and eight of the owner. The 8 rules that rest on Alice stop until the owner releases her stories. The 8 that rest on the owner stay. A hold adds no relation and no rule, but it can also silence an **objection**. If the source on hold spoke against a rule, `ask` may answer where it said `conflict` or `held` before. It then still names the source on hold and the cause.

**What is not detected**

- A **reworded**, translated or shortened copy. Its content is different, so it counts as a new origin.
- A program that passes something else as `content`, or a story that arrives as a general reference.
- Two live origins with equal content. They count as two until one of them is withdrawn.
- A copy of a record that the owner withdrew *by name* before it arrived, if an older program stored that withdrawal. It did not note whether the source was meant or only the name.
- A false root. The local program must assign it. If the owner withdrew a root before anything arrived there, a participant who is let in under that root with a text of the owner puts the owner's source on hold. Once participants gave such a root several contents, a hold from it no longer reaches what the owner supplied.

```sh
python -B -m unittest discover -s tests/integration -p test_copies_on_hold.py
```

**Limits.**

- Protection is opt-in for programs. Plain `admit` binds nothing. The [commands](reader-port.md#withdraw-a-story-or-a-reference) bind for you, through [origins.py](../../adapters/readers/origins.py).
- The store cannot detect a source that claims to be two origins. It notices a copy that hides where it came from only when the content is equal and one of the two is withdrawn, see [copies on hold](#copies-on-hold).
- A bound observation counts as evidence whether its state is `proposed` or `supported`. The caller decides what to bind.
- Withdrawing a record by name before it arrives cannot stop its origin before it is known. When the record arrives, its origin falls with it, as in the other order. Use `revoke_root` if you know the origin already.

```sh
python -B -m unittest discover -s tests/integration -p test_world_roots.py -v
python -B -m unittest discover -s tests/integration -p test_two_contents.py
```

## Verdict of a lesson

| Verdict | Meaning |
|---|---|
| `predicted_defect` | The guard holds for the recipient's facts, and the probe separates the current rule from the intended one. This is a prediction to check, not a verified bug |
| `inapplicable` | The lesson does not apply here. This does not show that the code is correct |
| `abstain` | A fact, frame, version or usable event is missing or in conflict. `needs` names the gap when one question could close it |

A missing fact is unknown, never false. A malformed fact also blocks a valid one about the same matter. A lesson contains no code and always arrives as a proposal.

## What the flow reader says

| Relation | Meaning |
|---|---|
| `reaches_must` | The analysis finds exactly one definition for this use |
| `reaches_may` | More than one definition, or an unbound name, is possible |
| `step_alias`, `step_project`, `step_element`, `step_collect`, `step_operate`, `step_call` | How a value enters the next definition: copied, read from a part, taken as an element, put in a container, computed, or passed through a call |
| `returned`, `tested` | The use feeds a return value or a condition |

Whatever syntax does not settle is listed under `unresolved`: names from outside the function, captured names, names rebound at an unknown time, annotations, stores into objects, dynamic names, code it did not reach, the implicit receiver of `super()` and names that may be unbound. Most real functions therefore produce a reading marked ambiguous.

`gates` is a separate helper. It finds membership tests that guard an update of the same state and reports `keep_unseen`, `keep_seen` or `unknown`, plus where the state starts (`call`, `iteration`, `caller`, `object`, `outside` or `unknown`). It answers `unknown` whenever the key or the state might have changed between the test and the update.

**Following values is not understanding behaviour.** The reader can say which assignment may reach a line. It cannot say what a called function does, whether a rule is right or what the author intended.

**Wider-than-true answers are expected.** The reader keeps paths that may never happen, for example a context manager that hides an exception. A `wider` result lists extra definitions. A `narrower` result misses one and should be treated as a defect.

## Commands

```sh
python -B -m unittest discover -s tests/unit -p test_profile.py -v
python -B -m unittest discover -s tests/unit -p test_flow.py -v
python -B -m unittest discover -s tests/integration -p test_code_admission.py -v
python -B scripts/flow_check.py --functions 2000 --seed 1 --strict
python -B scripts/flow_check.py --fuzz 500 --seed 1 --strict
```

`flow_check.py` reads functions from the local standard library, or from `--root`, and compiles them. It never runs them. It needs CPython 3.13. Before compiling, each name gets a line of its own, so every occurrence is compared by itself. `--fuzz` checks random functions instead. It prints JSON counts: `agree`, `wider`, `narrower`, `different`, `missing` and `extra`. `--strict` fails on any `narrower`, `different` or `missing` answer. `--show` and `--gates` print file and function names, so review that output before sharing it.

## Evidence so far

| Kind | State |
|---|---|
| Local demonstration | Tests in [test_profile.py](../../tests/unit/test_profile.py) and [test_flow.py](../../tests/unit/test_flow.py) |
| Measured agreement with CPython bytecode | CPython 3.13.10, `--functions 2500 --seed 601`: 21,844 of 21,851 uses agree, 7 are `wider`, none is `narrower`, `different` or `missing`. Development evidence: the reader was repaired against the same kind of sample |
| Reading quality of a learned reader, transfer or savings | Not measured |

**Evidence in the tests is a declared fixture.** The readings, the kept rows labelled `reviewed-fixture-run` and the owner's facts are invented and written by hand. They show how the rules react to evidence. They are not observations of a real system.

## Limits

- The keyed-filter profile covers one narrow rule with at most four key fields. It read none of 200 functions sampled from the standard library. Its parser refuses other shapes.
- The flow reader handles one function at a time, reads only the first top-level function of a region and makes no claim across calls. Changes inside an object are not tracked as new definitions, and any call may change its arguments.
- Agreement with bytecode is agreement about lines and names in one CPython version. It says nothing about behaviour. Value steps, gates and uses inside nested functions are not part of the comparison; unit tests cover them. The check depends on version-specific bytecode, so other Python versions need their own run.
- The flow reader's output is stored but never admitted, and lessons here are not connected to the exchange module.
