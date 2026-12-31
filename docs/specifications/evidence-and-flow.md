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

Evidence is a set of input rows with the indices that were kept. Each case is one call that starts with an empty memory. If the memory already held something, run the code again with the rows that filled it at the front, and report that run. `repeat` cannot replace this, because its first call starts with an empty memory too. Running it again helps only for `keep_unseen`. A `keep_seen` function that starts with a filled memory cannot be shown yet. The evidence must come from a listed origin, match the region and separate the stated rule from its nearest rivals. Weak or malformed evidence changes nothing. Where syntax does not establish how long the state lives, the evidence must also show two calls in a row (`repeat`). Where syntax does not confirm that the named fields are the whole key, it must list every column of a row (`row_fields`), and the cases must vary the others. Contrary evidence can dispute an admitted reading too. The code checks the name of the origin, not whether that process was really independent. An unresolved reading keeps its status after support, so the missing syntax proof stays visible.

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
- `withdraw` on an original observation revokes its root for good in that scope. A bound copy that arrives later gets the outcome `revoked` and supports nothing. `remove_alias` deletes one name and leaves the source. If that was its last name, an observation made from this source alone goes on counting. A rule on this source, or a record made from it and others, counts only beside such an observation, also one that waits or is `disputed`. `revoke_root` also works before anything has arrived. `evidence` lists active, disputed, revoked and unbound records, and what is [on hold](#copies-on-hold).
- **The owner takes back what is there.** What arrives afterwards under a withdrawn name, with this revision or a lower one, is kept, gets the outcome `withdrawn` and changes nothing: it never counts, revokes no root and puts nothing on hold. The order of the other messages does not matter, but it does matter whether something came before or after the owner's withdrawal. The result of `withdraw` names in `also_behind` the records from other stores that stood behind a root that falls.
- A record that names an unknown source waits in quarantine and is admitted when the source arrives.
- **Contents that contradict each other** support nothing: two texts of one origin, or two contents under one record name. What was made from them [waits](#contents-that-contradict-each-other).

**One fact with two complete reasons,** (a and b) or (c and d). It stands as long as one of them is complete. What is left of both never makes a reason together. What happens when c depends on a is decided by the kind of copy:

| Withdrawn | c is a source of its own | c was made from a | c is the text of a under another name |
|---|---|---|---|
| a | The fact stands through c and d | It falls, because c falls with a | It falls, because the text is withdrawn |
| c | It stands through a and b | It stands through a and b. The original stays | It falls, because the text is withdrawn |
| a and c | It falls | It falls | It falls |
| b and d | It falls | It falls | It falls |

Another fact beside it changes none of these, and a withdrawal that concerns only the other fact changes nothing that `ask` says about this one.

**File format.** A journal without bindings keeps schema `novoxpert.world.v1` and projects as before. The first binding or root revocation makes it `novoxpert.world.v2`. Older code refuses that file, because it would ignore the revocations.

### Who may withdraw

A record can name its `supplier` in its provenance. The local program that admits the record sets it, never the sender. The name of the store then carries the same name after its first colon, for example `reader:dana`. Otherwise `admit` and `admit_evidence` raise `StoreRefused` with the `reason` `store_without_supplier_name`, and nothing is stored. So nobody can contradict or replace the record of somebody else. `withdraw`, `remove_alias` and `revoke_root` take the caller as `by`:

| Caller | May withdraw |
|---|---|
| No `by`: the local owner | Anything in the own journal. The [commands](reader-port.md#confirm-teach-ask-and-withdraw) call it this way, and their `--by` is only a recorded name. Only [`receive`](shared-rule.md) passes the name of a participant, the one given with `--from` |
| `by="name"`: a participant, even if the name equals the owner's | Only what this participant supplied |

- **Result.** A participant gets a `TakenBack` with the status `withdrawn`, or `waiting` when nothing has arrived yet. `still_supplied_by` names everybody else behind the same origin. `None` stands for a record without a supplier.
- **Refusal.** If only others supplied the target, the call raises `WithdrawalRefused`. The attempt is noted in `quarantine`, and nothing of theirs changes.
- **Order.** Each withdrawal is remembered for the participant that sent it, also after a refusal and before the source arrives. The same messages therefore give the same state in every order. What arrives after its own withdrawal gets the outcome `withdrawn`. The owner's `withdraw` takes back [what is there](#withdrawal-by-origin).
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

- **It counts again** while another record that stands says the same about the same origins, for example because Ben reads the story himself or Eve reads it as Dana did. "The same" means an equal payload and equal origins. Only a record that `project` shows as `supported` can do this: no proposal, no disputed record, and none whose name was removed. If [several contents](#contents-that-contradict-each-other) came under the name of the record that was taken back, each of them must be said. Records that support each other in a circle do not count for this.
- **Everything further on waits too:** what was made from Ben's record, and from that. Each names the record at the beginning. If a record in between was taken back as well, only that one is named, because only its content matters. If another record that stands says what Ben's record says, Ben's own record still waits, but what was made from it counts.
- **Who took it back** does not matter. `null` stands for the local owner. `remove_alias` takes only a name and has no such effect.
- **Your own records too.** Otherwise a participant's withdrawal never puts on hold what the owner of the journal supplied. Here it can, if the owner's record was made from the participant's reading: the owner chose to build on it. The way out: the owner reads the source and stores the same statement as a record of their own. If it says what the participant's reading said, the record that waits counts again.
- **An original is different.** What was made from it stands while anybody stands behind its origin, see [who may withdraw](#who-may-withdraw).
- **`release` does not apply.** It is about two sources that are equal, and here a record is wrong. [`ask`](reader-port.md#a-copy-of-a-withdrawn-story) lists such a record in `on_hold` with the reason.
- **Order and files.** The same messages give the same state in every order. The file becomes `novoxpert.world.v5` as soon as something in it was made from a record that was taken back, also while another record still supports it. That one can fall later, and older code does not know what depends on it. So older code refuses the file. A record stored by an older program does not say what it was made from, so it stays as it was.
- **Known limit.** The search for the records at the beginning starts once for each record that was taken back. So many of them above one long chain cost their product: 100 above a chain of 1,000 records took 0.16 s for one reading, and one took 0.04 s.

```sh
python -B -m unittest discover -s tests/integration -p test_made_from_taken_back.py
```

### Contents that contradict each other

**What is disputed supports nothing, and nothing made from it counts.** It is put on hold with a reason. It is never deleted.

**Who can meet this:** mostly somebody whose program stores what participants send, through `admit_story` or `admit_evidence`. With the commands of `v3.py` alone a text is its own origin. Another text under the same story name is then another origin, so no origin gets two texts.

**Two cases are left with the commands.** The first: you `read` a corrected text under the old story name. Each relation that is found again is then one name with two contents, and it is `disputed`. Give the corrected text a new story name. Or withdraw the old story: its reading falls, and the new one is left as a proposal that you can confirm.

The second comes with files: one sender gave one number to two teachings, for example with an earlier version of `share`. Then [neither counts](shared-rule.md), and `ask` names only the rule that came first. It ends when the sender takes the rule back and shares it again.

A **content** is what a record says together with what it was made from: its `root` with the text, its `upstream` or its `clauses`. The same content twice is no contradiction. There are two kinds:

| Contradiction | Example | `disputed` | On hold |
|---|---|---|---|
| **One name, several contents:** the same record name and revision came with different contents | Dana sends two readings under one name. Or Alice sends one story name with two texts, also through `admit_story` | This record. As soon as one of the contents is stored, `project` lists the record in `conflicts`, for good | What was made from this record, and everything further on |
| **One origin, several texts:** the records for one `root` give it different texts. Every content counts here that has not fallen, also one of a disputed record | Alice and Mallory give two texts for one root | The originals of this root | Everything that rests on this root, except what was made from an older text |

An origin for which only disputed records stand supports nothing either. A rule with another complete support set still counts.

`project` shows the reason and where it begins:

```json
{"state": "on_hold", "reason": "made from contents that contradict each other",
 "made_from": [{"record": "[\"local-owner\",\"reader:dana\",...]", "contents_by": ["dana"]},
               {"origin": "story-17", "texts": [{"records": ["..."], "supplied_by": ["alice"]},
                                                {"records": ["..."], "supplied_by": ["mallory"]}]}]}
```

- **`record`** is a record with several contents. `contents_by` names everybody who supplied one of them. It also stands here if the origin rests on this record.
- **`origin`** stands here if several records give its texts. For each text it names the records and their suppliers.
- **A record that was [taken back](#made-from-a-record-that-was-taken-back)** can stand beside them, with `taken_back_by`. A record with several contents has both fields if all of them were taken back. Then the reason is `made from a record that was taken back and from contents that contradict each other`.

**A content can fall alone.** It falls when a record with only this content would not be shown any more: its supplier took it back, or its origins were revoked, taken back by everybody or replaced. If two or more are left, the record stays `disputed`. If one is left, the record says this one and counts again. If none is left, it is not shown. A content whose source has not arrived yet makes the record `disputed` too, but alone it is not shown. If only such contents are left, what was made from the record is not shown either, until a source arrives.

**How it ends:**

| What happens | The record itself | What was made from it before |
|---|---|---|
| One name: a new revision comes | The new revision counts | Waits |
| One name: all contents but one fall | The last one counts | Waits |
| One name: the origins of all contents are withdrawn | Not shown | Falls with them |
| One name: the record is taken back, or its name is removed | Not shown | Waits |
| One origin: only one text is left, because the others were taken back, replaced by a new revision, or lost their name | The originals with this text count | Counts, if it was made from this text. What was made from another text is `disputed`. A rule names origins and not texts, so it counts |

**Why what was made from such a record waits for good:** nobody knows which content was used. It counts again only while **every** content that ever came under this name and revision is also said by a record that stands. As above, that means an equal payload and equal origins, for an original also an equal text, and the state `supported`. The record itself can be the one that says its last content. Each content can be said alone, also if they have different origins. But then the origins of what was made from this record are not known, so nothing says the same as *that*. The usual way out is to make it again, from the new revision or directly from the source.

- **A story that `admit_story` stored with two texts.** It writes revision 1 unless you pass `revision`. Alice ends the dispute with the right text and `revision=2`.
- **An old text stays `disputed`.** What was made from none of the texts that an origin has now, or from two of them at once, is `disputed` and not on hold, also while the dispute lasts. The same holds further on, if one of the contents was such an old text.
- **If the last name of an origin is removed** while its records gave different texts, everything that rests on it waits on: nobody can say which text was right. A text that its own supplier had replaced does not come back.
- **One wrong text of an origin.** `withdraw` by the owner takes the whole origin. To remove only the text of Mallory, the owner calls `remove_alias(owner, store, store + "/" + record, revision)` for that record. This is a method of the journal and not a command of `v3.py`. [`ask`](reader-port.md#a-copy-of-a-withdrawn-story) names who gave each text, with the store, the record and the revision.
- **`withdraw` by the owner on an original with several contents** withdraws the origins of all that are there. Its result names the records of others behind them.
- **One person gave both texts under two record names.** `withdraw` with their name takes back everything that they supplied for this origin, so both. To keep the right one, they correct the wrong record with a new revision, or remove its name.
- **Known limit: a rule may come back that was taught on the wrong text.** A rule names the origin, so it counts again whichever text is left, and nobody notices. Look at the rules that were taught on this story. `ask` names the story and the person for each rule that it uses. Take the one that does not fit back with `v3.py withdraw --rule`.
- **Order.** The same messages give the same state in every order, and a disputed record shows the same content in every order. The same content once more changes nothing, also without its origins, as long as the name has a content with origins. One exception from the order: if it comes once more with another `state` or from another supplier, the first one stays.
- **Files.** The file becomes `novoxpert.world.v6` as soon as one name has several contents, one of them is stored, and something in the file is bound to an origin. Older code refuses it, because it would count what waits. Earlier versions kept only the digest of a second content. In a journal from before, such a content is unknown: the record stays `disputed` until a new revision comes, and what was made from it waits.

**Known limit: one text can stop a whole origin.** Whoever is let in under the origin of somebody else can give it another text, and then everything that rests on this origin waits. The journal cannot know who is right. **What you can do:** look in `ask` who gave each text, and remove the wrong one with `remove_alias`, a method of the journal and not a command. What was made from the right one then counts again. The same person can do it again with a new revision or a new name. So the program that assigns the origins also has to stop letting this person in under that origin.

**How many records stop counting,** in a chain in which each record was made from the one before and has one record beside it. "Before" is the journal without this rule:

| Records in the chain | Second text under the origin, before and now | Second content under one record name, before | Now | On another source |
|---:|---:|---:|---:|---:|
| 2 | 7 | 1 | 5 | 0 |
| 4 | 11 | 1 | 9 | 0 |
| 8 | 19 | 1 | 17 | 0 |
| 16 | 35 | 1 | 33 | 0 |
| 32 | 67 | 1 | 65 | 0 |

- **Second text under the origin:** the story, its first reading, the chain, the records beside it, and the rule that rests on this story alone. Before, they were `disputed`, and the rule disappeared. Now only the story is `disputed`. The others wait with the reason and name both texts.
- **Second content under one name:** only the participant, or the program that speaks for them, can cause this under their own name.
- A rule with a second support that is sound goes on in every row.

```sh
python -B -m unittest discover -s tests/integration -p test_contradictions.py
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
- **Not a copy.** The supplier who took a source back may supply it again as a new revision under the same name, with a new `root`. Under the old one it never counts again for them. Therefore a person can teach a rule again after `withdraw --rule`. A new revision does not undo a withdrawal by the owner.
- **Files.** The first hold or release makes the file `novoxpert.world.v4`. Older code refuses it, because it would count the copy. A file from before is read with the hold and marked at the next write.

**The price.** The store cannot know who copied from whom. Mallory can copy a story of Alice under a new root and withdraw the copy, and then the story of Alice is on hold. In the test, with invented participants, Mallory does this to eight stories of Alice and eight of the owner. The 8 rules that rest on Alice stop until the owner releases her stories. The 8 that rest on the owner stay. A hold adds no relation and no rule, but it can also silence an **objection**. If the source on hold spoke against a rule, `ask` may answer where it said `conflict` or `held` before. It then still names the source on hold and the cause.

**What is not detected**

- A **reworded**, translated or shortened copy. Its content is different, so it counts as a new origin.
- A program that passes something else as `content`, or a story that arrives as a general reference.
- Two live origins with equal content. They count as two until one of them is withdrawn.
- A copy of a record that came only after the owner had withdrawn its name. `revoke_root` does not have this gap.
- A false root. The local program must assign it. If the owner withdrew a root before anything arrived there, a participant who is let in under that root with a text of the owner puts the owner's source on hold. Once participants gave such a root several contents, a hold from it no longer reaches what the owner supplied.

```sh
python -B -m unittest discover -s tests/integration -p test_copies_on_hold.py
```

**Limits.**

- Protection is opt-in for programs. Plain `admit` binds nothing. The [commands](reader-port.md#withdraw-a-story-or-a-reference) bind for you, through [origins.py](../../adapters/readers/origins.py).
- The store cannot detect a source that claims to be two origins. It notices a copy that hides where it came from only when the content is equal and one of the two is withdrawn, see [copies on hold](#copies-on-hold).
- A bound observation counts as evidence whether its state is `proposed` or `supported`. The caller decides what to bind.
- Withdrawing a name before its first arrival blocks that name only. Use `revoke_root` for the origin.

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

A frame that is known and does not fit gives `inapplicable`, for example a memory that lives longer than one call. An unknown one gives `abstain` with `needs: frame`.

A missing fact is unknown, never false. A malformed fact also blocks a valid one about the same matter. `consumed` names every fact that the result rests on, also a malformed one that blocks another and those that kept an earlier key field from being used: taking away a fact that is not named changes nothing. A lesson contains no code and always arrives as a proposal.

### An exception to a lesson

A lesson says: leave the group out of the key, and rows are lost. That is wrong where the key already fixes the group, for example when one warehouse belongs to one shop. Such an exception is a record of its own, `novoxpert.exception/1`, with the digest of the lesson and `unless: the_key_already_belongs_to_one_group`. The lesson is not changed.

What fixes what is a fact with the predicate `belongs_to_one:<group>` and the value `yes` or `no`:

- **One field.** Subject `field:warehouse`. Two rows with the same warehouse have the same group.
- **Several fields together.** Subject `fields:["day","warehouse"]`. Two rows that are equal in all of them have the same group. The names are sorted by code point, without spaces and with only the escapes that JSON requires. Another spelling of the same fields is malformed. Text that is no list of at least two names, or that repeats a name, says nothing: `["a","a","b"]` is no statement about `a` and `b`, not even a malformed one.

A relation may run over several facts, in one direction only. It may pass through joint facts.

| Exception | The key fixes the group | Not known | It does not |
|---|---|---|---|
| Supported | `inapplicable`, reason `exception` | `abstain`, reason `exception_unknown` | `predicted_defect` |
| In doubt now, or made for an earlier revision of the lesson | `abstain`, reason `exception_held` | `abstain`, reason `exception_held` | `predicted_defect` |
| Withdrawn, or only proposed | As without it | As without it | As without it |

*In doubt* is a matter that is stated and is neither a sound `yes` nor a sound `no`: malformed, disputed, on hold, or with different voices beside each other. *Sound* means not in doubt.

"It does not" needs that no path of `yes` leads from the key to the group, and a `no` that is not in doubt about all other key fields together, or about more fields than these. Single `no`s are not enough, because several fields can fix the group that no single one fixes. Fields outside the key count there too. A missing, malformed or disputed fact is not known. With one key field nothing else is left that could fix the group: it does not, and the exception is named all the same. If a supported exception stands beside one on hold, only the supported one counts and is named.

**A doubt beside such a `no`.** The `no` about the other key fields does not say what the accused field and the others do together. A statement in doubt can open a way there. So the lesson looks whether the doubts leave a way open. It does this only where no path of `yes` leads from the key to the group, a `no` that is not in doubt is stated about all other key fields or more, and none about the whole key or more.

A `no` in doubt is one of these doubts too, because a person may answer `yes`. A statement with its target among its fields is none, because no reply can make it a `yes`.

1. Leave out every sound `yes` that a sound `no` contests. What a `no` contests is described below. Only sound `yes` are followed for this.
2. Leave out every doubt that a sound `no` would contest if this one doubt were a `yes` and all others were absent. The `no` answers it already.
3. If what is left gives a path from the key to the group, with the doubts read as `yes`, the answer is "not known", and `needs` asks about the whole key, with two key fields too. Otherwise the lesson accuses.

So the lesson does not accuse while replies to the stated doubts, each about one matter, could still give the exception. It sometimes asks although no reply can: two doubts on one way may only together contradict a `no`. The more fields the key has, the more often this happens.

Examples. `f` is the accused field and `g` the group:

| Key | Stated | Answer | Why |
|---|---|---|---|
| `f`, `x`, `y` | `["x","y"]→g no`, `["f","y"]→g` in doubt | asks | `["f","y"]→g yes` would be a path |
| `f`, `w` | `w→g no`, `["f","k"]→g yes`, `w→k` in doubt | asks | `w→k yes` would complete the path |
| `f`, `w` | `["k","w"]→g no`, `w→g` in doubt | accuses | If `k` and `w` together do not fix `g`, `w` alone does not |
| `f`, `w` | `w→g no`, `["k","w"]→g` in doubt | accuses | Nothing leads from the key to `k` |
| `f`, `w` | `w→g no`, `["k","w"]→g` in doubt, `w→k yes` | accuses | If the doubt were a `yes`, `w` would fix `g` by way of `k`. The `no` answers that (step 2) |

**The reply.** After a sound `no` about the whole key the lesson accuses. After a sound `yes` the key fixes the group, unless a `no` contests that `yes`: then the lesson names the contradiction. The reply is sound at once if nothing broken or contrary is stated about the whole key itself. Otherwise the reply is two acts, a `no` as well as a `yes`: it arrives, and the broken or contrary statement is withdrawn. Without the second act the matter stays in doubt, and the lesson asks the same question again. Example: `w→g no` and `["f","w"]→g` malformed. The reply `["f","w"]→g no` alone changes nothing. `needs` does not say that something has to be withdrawn. `consumed` names the statement.

**Several accused fields.** The lesson can accuse more than one key field. They are looked at in the order of the key.

1. The first field with a predicted defect gives the answer, also when an earlier one is excepted or not known. A group for which `partitioned_upstream` is missing, in conflict or `yes` ends the search in the same way, with its own `abstain`.
2. Otherwise one field that is not known, or whose exception is on hold, is enough for `abstain`, also when another field is excepted. Reason and `needs` belong to the first such field.
3. Otherwise a key field without a usable `namespace` gives `abstain` with the reason `unknown_fact`. `needs` names the first: `fact:namespace:day` when nothing is stated, `conflict:namespace:day` when what is stated is malformed, disputed or contradicts itself, also when a malformed fact is all there is.
4. Only then does an exception give `inapplicable`.

`consumed` names the facts of the accused fields up to the one that gives the answer, and the `namespace` facts of key fields without a usable one. The `namespace` fact of a `global` key field is named only where the answer is `inapplicable` or has the reason `unknown_fact`: without it, `needs` could name this field instead. For the other answers, taking it away changes nothing.

**A contested path does not except.** A path is a chain of `yes` from some key fields to the group. The accused field may be one of the first fields, but not the only one. A `no` contests every `yes` that can be used on a way from its fields to its target, because these statements and the `no` cannot all be true. An exception needs a path without a contested `yes`. Where one path is contested, another one is tried.

Example: `a→shop yes`, `b→a yes`, `b→shop no`. One of the three is wrong, and it may be `a→shop`. So `a` does not except. It still does not if `b→m yes` and `m→shop yes` are added: a second way from `b` to the shop says nothing in favour of `a→shop`. With `c→shop yes` and `c` in the key, the path from `c` excepts.

What a `no` contests is found in two walks:

1. Forwards from its fields. A `yes` is followed when all its fields are reached. It is not followed when the target of the `no` is among its fields, or when it leads to a field of the `no`.
2. If the target is reached, backwards from it. Every followed `yes` that leads to the target is contested, and so is every followed `yes` that leads to a field of a contested one.

What counts as a `no` and as a `yes`:

- **A `yes`** that is malformed, disputed, on hold, or stands beside a `no` or a malformed fact about the same matter is not known. It is no step of a path, and it helps no `no` to contest.
- **A malformed fact contests nothing.** This includes a fact with its target among its fields. It says nothing readable, so it contradicts nothing. An earlier version of this page said the opposite.
- **A `no` in doubt contests until it is withdrawn.** It is in doubt when it is disputed or on hold, or when a `yes` or a malformed fact stands beside it. A needless question costs a person a moment, and a wrong exception hides a defect. This has a price. In 30,000 random worlds with 5 % wrong statements and 5 % statements disputed at random, these doubts alone silenced 183 of 4,587 exceptions, and 92 % of these were right. That was a trial before building, with a form of the rule that tried no second path from the same fields.

**Which path is named.** Fewer first fields come first, then the order of the key. Every name reached gets a number: first the first fields in the order of the key, then the new names round by round. In each round, every `yes` whose fields all had a number before the round can give its target one. If several give the same target, the one with the lowest sorted list of numbers counts. The new names of a round are numbered in the order of these lists. The path consists of the statements that gave the group and, going back, their fields. If the first fields are several and the accused one is among them, a `yes` about the accused field alone is not followed.

**What `consumed` names,** besides the exception:

| Answer | Facts about what belongs to what |
|---|---|
| The key fixes the group | The path, and every fact of a matter with a `yes` that is not known only because of another voice or a doubt, if that `yes` would help a `no` to contest the path |
| Not known, no path of `yes` at all, and "It does not", except in the next row | Every fact *near the key*: another key field than the accused one is among its fields, or the target of a fact near the key is |
| The case of a doubt beside such a `no`, with either answer: no path of `yes`, a sound `no` about all other key fields or more, and none about the whole key or more | The same, and every `no`, also one in doubt, that contests a fact near the key when all doubts are read as `yes`, with all that it contests. Among them are the doubts that leave a way open, and each `no` that answers one |
| Not known, every path is contested | Every fact near the key, and every `no` that contests a fact near the key, with all that it contests. A `yes` that is not known only because of another voice or a doubt counts here as if it stood |

With two key fields, `needs` asks about the other field, for example `fact:belongs_to_one:warehouse:shop`, except beside a sound `no` about it: then it asks about both together. With three or more it asks once about the whole key, also when an answer in doubt is there, for example `fact:belongs_to_one:["day","order_no","warehouse"]:shop`. Put to a person: "Can two rows with the same day, order number and warehouse belong to different shops?" Yes means the value `no`. If every path is contested, a new answer would not help. Then `needs` names a `no`, for example `conflict:belongs_to_one:["a","b"]:m`, and somebody has to say which statement is wrong. If that `no` is in doubt, it says so: `conflict_in_doubt:belongs_to_one:["a","b"]:m`. Take the path that would be named if nothing were contested. Of all `no` that contest one of its steps, the one with the fewest fields is named, then the first by the sorted list of its fields, then by its target. For an exception on hold, `needs` is `exception:` and the first of its records by name.

Every `predicted_defect` says in the field `exception` what is known. No other finding has the field. Here an exception that is on hold, or was made for an earlier revision, counts like a supported one. A finding without it is older and says nothing about it.

| `exception` | Meaning |
|---|---|
| `none_known` | No exception counts, and the key has two or more fields |
| `none_applies` | The key has one field, or an exception counts and a `no` that is not in doubt is stated about the whole key, the accused field included, or about more fields |
| `whole_key_open` | An exception counts, but no `no` that is not in doubt says that the accused field and the others together do not fix the group |

[lesson_journal.py](../../core/orchestration/lesson_journal.py) reads the lesson, its facts and its exceptions from one scope of the world journal. It gives no finding unless the lesson is supported, and it leaves proposed records out. Disputed facts and facts on hold count as malformed, but a `no` among them still contests until it is withdrawn. There `consumed` names records, so the order of arrival does not show.

**Limits**

1. With three or more key fields the lesson finds the place and asks. The answer is the judgement of the person who gives it.
2. `whole_key_open` can be a false accusation.
3. It asks in some cases where the stated facts already prove the defect.
4. Without an exception that counts, joint facts change nothing.
5. If the relations run in a circle, a `no` can contest a `yes` that no shortest contradiction needs. The lesson then asks once too often. It never excepts too often for this reason. Deciding it exactly would take too long in large circles.
6. What the accused field alone belongs to is not followed when the path begins with that field. A relation that needs such a step is not seen.
7. One wrong `no` contests everything on its ways, also what is right. The lesson does not know which statement is wrong. A person says it.
8. A reply is taken to change one matter. Taking back an origin can change several. Example: `w→g no`, `["f","w"]→k yes`, `k→a yes`, `a→b yes`. Two facts were read from one story: `k→b no`, and `b→g no`, against which somebody else says `yes`. The lesson accuses, because `k→b no` contests `k→a` and `a→b`. If the story is taken back, both `no` fall, and the same key is excepted.
9. An accusation can become a question. If a reply to a doubt gives a path that a `no` contests, the lesson accuses before the reply and asks after it.
10. For each target of a doubt the program walks once along the sound `yes` that follow it. Without a circle the work therefore grows with the number of these targets times the number of statements on the way: 1,805 facts with 300 targets took about one second, 6,005 facts with 1,000 targets 12 seconds. With circles it can be far more: 1,806 facts, built for this purpose, took 82 seconds. The program sets no bound of its own. Facts that others can send must not reach it without one.

An exception has one form, one level and no exception of its own. Exceptions are supplied, not found. All test cases are invented. A plain list of rules with sources can do the same.

```sh
python -B -m unittest discover -s tests/unit -p test_lesson_exception.py -v
```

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
