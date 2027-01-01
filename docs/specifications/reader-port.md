# ReaderPort · JSON contract between the core and a local reader

[Design 3.0](../V3.md) · [Adapter](../../core/orchestration/reader.py) · [Tests](../../tests/unit/test_reader.py) · [Exchange boundary](README.md)

**Version 1, Implemented on the adapter side.** A reader is a separate local program. The core sends one request on standard input and reads one response from standard output. No reader code, weights or data enter this repository. The reader's own license applies to it. The ERGT engine is developed in the public [ERGT repository](https://github.com/jalaljafari2009/ERGT) under MIT. This contract did not change when it became public.

## Locating a reader

Set `NOVOX_ERGT_HOME` to an absolute folder that contains `ergt_reader.py`. The adapter runs it as `python -I -B ergt_reader.py` with a minimal environment, the folder as working directory and a timeout, 30 seconds unless the caller sets another. It never imports the reader into the core process.

| Situation | Adapter result (`provider`, `status`, `reason`) |
|---|---|
| Variable unset | `unavailable`, `unavailable`, `not_configured` |
| Relative path | `unavailable`, `unavailable`, `home_not_absolute` |
| Folder or entry missing | `unavailable`, `unavailable`, `not_installed` |
| Non-zero exit, timeout, malformed JSON | `unavailable`, `unavailable`, `reader_failed` / `timeout` / `malformed_response` |
| Unknown response schema | `unavailable`, `incompatible`, `response_schema` |
| Version not accepted by the caller | `unavailable`, `incompatible`, `reader_version` |
| Reader declines the task | `unavailable`, `unsupported_task`, the reader's reason |
| Profile or decision present but malformed | `unavailable`, `unavailable`, `malformed_profile` / `malformed_decision` |
| Valid reading | `ergt`, `proposed`, the reader's reason |

No row falls back to a fixture.

## Request `novoxpert.reader.request/1`

```json
{"schema": "novoxpert.reader.request/1",
 "task": "kinship_text",
 "region": {"source": "story-1", "text": "...", "start": 0, "end": 42},
 "context": {},
 "accept_readers": ["ergt-nt3/example"]}
```

`context` holds task inputs that are not in the text, such as the question and the declared genders of a kinship story. It is empty unless the caller supplies it, and it must never hold an answer.

`accept_readers` is `null` or the list of reader versions the caller can use.

## Response `novoxpert.reader.response/1`

```json
{"schema": "novoxpert.reader.response/1",
 "status": "proposed",
 "reason": "short machine code",
 "reader": {"family": "ergt-nt3", "version": "ergt-nt3/example",
            "fingerprint": "sha256:...", "tasks": ["kinship_text"]},
 "reading": {"source": "story-1",
             "bindings": [{"head": "e0", "tail": "e1", "relation": "mother",
                           "span": [0, 29], "score": 0.97}],
             "alternatives": [],
             "unresolved": []}}
```

- `status` is one of `proposed`, `unavailable`, `unsupported_task`, `incompatible`, `invalid_request`. `reading` is present only with `proposed`.
- A binding is directed and typed. `span` indexes the request text. `score`, when given, lies in [0, 1] and is comparable only within one reader version.
- `alternatives` holds competing binding sets. `unresolved` names what could not be bound, for example `issuer:msg:1`. Either makes the reading ambiguous, and the core keeps both readings apart.
- Unknown fields, spans outside the text and a `source` that differs from the request are refused.
- Dense pair tensors are never sent or stored.

### Optional records inside `reader`

`profile` says how the reader ran. Leave it out, or send exactly these fields. A reader that leaves it out still works and is shown as "not reported".

| Field | Value |
|---|---|
| `requested`, `used`, `reason` | Non-empty text. The two names differ when the reader took another path |
| `fallback` | `true` when `used` replaced the requested profile |
| `error_type` | Name of the error behind the fallback, or `null` |
| `threads` | Integer, at least 1 |
| `closure_calls` | Integer, at least 0 |
| `closure_function` | Text or `null` |
| `steps_executed` | Integer, at least 0, or `null` |

`decision` is the reader's own answer to a two-way question: `{"answer": "...", "candidate_costs": [a, b]}`. Each cost is a finite number, or `null` when there is none. It is a proposal like the reading. It is shown and not stored.

These records are the reader's statement about itself. The adapter checks their form, not their truth.

### Two things called "profile"

| | Performance profile | Shape profile |
|---|---|---|
| Where | The `profile` record above, parsed by [reader.py](../../core/orchestration/reader.py) | [profile.py](../../core/orchestration/profile.py), named `py.keyed_filter/2` |
| Says | How the reader ran: path taken, fallback, threads | What form a code reading must have, and whether syntax or evidence supports it |
| Comes from | The reader, about itself | A check that runs after the reading is frozen |
| Changes what may be relied on | Never. It is provenance | Yes. It sets the status of the reading, see [evidence and flow](evidence-and-flow.md) |

A fast or a fallback run is not a better or worse reading, and an admitted reading says nothing about speed.

## Providers

| Provider | Selected by | What it is |
|---|---|---|
| `fixture` | An explicit `FixtureReader` in rehearsals | A test double. Never for user input, scores or release evidence. |
| `ergt` | `reader_for("real")` and `NOVOX_ERGT_HOME` | The local ERGT install described below. |
| `ast-baseline` | Direct use of [`AstBaselineReader`](../../adapters/readers/ast_baseline.py) only | A **non-learned** rule over Python's `ast` module for the task `python_duplicate_filter`. It is not ERGT and not a learned reader. `reader_for` never returns it, and it never replaces a missing ERGT install. |

The AST baseline parses and never executes the code it reads. It accepts one Python function that keeps the first record of each key: empty `seen` and output containers, one `for` loop over a parameter, then a return of the output. The loop is written as `if key in seen: continue` or as `if key not in seen:`. It returns typed spans as `type` bindings (`record`, `position`, `key`, `field:i`, `condition`, `insert_key`, `append_record`) and the relations `provides`, `component_i`, `tested_by`, `stored_by`, `emitted_by` and `guards`. Each span indexes the request text in characters. The match is syntactic. It assumes that field reads have no side effects and that keys are hashable. Any other shape gives `unavailable` with a reason such as `syntax_error:line_3` or `unsupported_shape:expected_one_loop:line_2`. Other tasks give `unsupported_task`. Every answer passes the same `check_response` validator as ERGT answers. It also runs as a contract program, `python -I -B adapters/readers/ast_baseline.py`. It is the baseline that a learned code reader must beat on AST-defined targets ([tests](../../tests/unit/test_ast_reader.py)).

Two more non-learned parser readers use the same provider label for the tasks `py.keyed_filter/2` and `py.flow/1`. They are also used directly only. See [evidence and flow](evidence-and-flow.md).

## One request from the command line

[`v3.py read`](../../applications/cli/v3.py) sends one text to the configured ERGT reader and to nothing else. It has no fixture or parser option, and an unknown option is refused.

```sh
python -B applications/cli/v3.py read kinship_text --text-file story.txt --gender Ava=female --gender Ben=male --gender Cleo=female --question Ava Cleo --world world.sqlite3
python -B applications/cli/v3.py read a3_problem_text --text-file problem.txt --timeout 600
```

Set `NOVOX_ERGT_HOME`. Set `NOVOX_ERGT_PYTHON` to an interpreter when the reader needs one other than the one that runs the command. The timeout is 180 seconds unless you set another.

- The output always holds `provider`, `reader`, `profile`, `status` and `reason`. The exit code is 0 only for a usable reading stored without a conflict.
- The reader must name itself `ergt-nt3/...` for `kinship_text` or `ergt-a3/...` for `a3_problem_text` and give a `sha256:` fingerprint. Otherwise the result is `incompatible` with `reader_identity`. This stops another program from passing under its own name. It cannot detect a program that lies about its name.
- Relations are stored as proposals. `answer` uses supported records only. `proposal` composes the unconfirmed relations of this reading and is labelled so.
- Without `--world` nothing outlives the command.

`v3.py status` says whether a reader is installed. It locates the program and does not run it.

## Confirm, teach, ask and withdraw

`read` stores proposals, and its `answer` stays `missing` until a person confirms relations and teaches the rule that joins them. These commands work on an existing journal and start no reader.

```sh
python -B applications/cli/v3.py confirm --world world.sqlite3 --source story-1 --relation Ava brother Ben --by Mina
python -B applications/cli/v3.py confirm --world world.sqlite3 --source story-1 --relation Ben daughter Cleo --by Mina
python -B applications/cli/v3.py teach --world world.sqlite3 --rule brother daughter niece --story story-1 --by Mina
python -B applications/cli/v3.py ask --world world.sqlite3 --question Ava Cleo
python -B applications/cli/v3.py withdraw --world world.sqlite3 --rule brother daughter --by Mina
```

- `--source` and `--story` take the `source` name that `read` printed. Give each text a name with `read --source`.
- **Two commands at the same time give the result of one of the two orders.** `ask`, `draft`, `pursue`, `confirm`, `teach`, `challenge`, `withdraw` and `release` see one state of the journal from start to end, and a writer waits until they have finished. Only the search for the hint of `ask` goes on after that. After about 30 seconds it answers `world_busy` and has changed nothing. **`receive` and `install` are not among them.** After `world_busy` they may have stored a part. Run them again, and they finish it.
- **A writer waits longest beside `pursue` and beside `draft` without an answer,** because both read the whole journal. In [one measurement](../../research/benchmarks/world-index-1/results/waiting-after.json) with 10,000 records and the index, `withdraw` waited about 18 seconds beside `pursue` and 12 beside `draft`. Without the index it waited over 30 seconds beside `pursue`, and four of six were refused with `world_busy`.
- **For other programs:** inside `one_state(writes=True)` do not catch an error of the journal and go on. The half that was done would then be stored.
- `confirm` and `withdraw` act on one record. If several match, the command lists them and changes nothing. Choose with `--source` or `--record`.
- A contested, disputed or unadmitted relation cannot be confirmed.
- `teach` needs a story that is stored in the same scope, or `--reference TEXT` for a rule that comes from no story. One teaching makes a rule `provisional`, see [provisional and confirmed](#provisional-and-confirmed).
- `ask` changes nothing. It names who confirmed each relation it used, and the state and origins of each rule. If several paths give the same answer, `facts` and `rules` are those of one of them. It does not show what stands on other paths, except [rules under doubt](#which-status-wins) that would turn the answer into a conflict. Withdrawing a teaching there can turn the answer into a conflict.
- `missing` lists pairs of relations without a rule, never a missing relation. If the list is empty, no chain of at most four relations that this `ask` may use joins the two people. With `--source`, only relations of that source count.
- **`ask` follows paths of at most four links.** If a longer path joins the two people too, `ask` says so in the field `search_limit`, whatever the status is:

  ```json
  {"search_limit": {"links": 4, "hint": "Only paths of up to 4 links are followed. A longer path also joins these two people. It was not looked at, and it may lead to an answer or to a different one."}}
  ```

  The status stays as it is. No path meets a person twice, so a way that only leads back is not mentioned. `read`, `draft` and `pursue` use the same field.

  With an [index](../../research/benchmarks/world-index-1/README.md), `ask` looks for one longer path among at most 5,000 relations. If that does not settle it, the field contains `"determined": false`, and its hint says that a longer path is neither found nor excluded. Reading without the index would settle it. Without `determined`, a longer path was found.
- **One record with a wrong shape stops nothing, and it is named.** Another program can store a relation without a name, or a list where an object belongs. Such a record supports nothing. The field `unreadable` names it: its `record` name, its `store`, who supplied it, and the `problem`. `withdraw --record NAME` alone takes it back, with `--source STORE` if two stores use the name. [One module](../../core/orchestration/shape.py) decides what a right shape is, when reading and when storing. The program refuses to store a wrong one with `wrong_shape`. The journal itself takes any payload. Three limits:
  - **A damaged doubt still counts.** If a challenge or refutation has a fault elsewhere and still names its rule in `refutes`, it goes on holding this rule as a sound one would. `unreadable` then gives the rule in `doubts`, and withdrawing the record ends it. It does not count as one of the two challenges that a confirmed rule needs.
  - **It can still contradict an origin, or replace an older revision of its own name,** like any record of its store. An answer that rests on that origin or revision is then gone.
  - **A newer version may have written it.** If the `problem` is an unknown schema, update the program before you withdraw the record. An older version also stored a few forms that are refused now, for example a `source` that is empty or longer than 500 signs.
- **`read_everything` says why a command was slow.** Every request in the scope also reads its unreadable records, to name them. Above 100 of them a request reads the whole journal instead. The answer is the same. The field gives the number at which it stopped counting, and the records that the owner has withdrawn do not count.
- `withdraw` restores the earlier answer. A withdrawn relation does not come back when the text is read again. `withdraw --rule` removes every result, confirmation and teaching of that pair and lists the results in `rules_stopped`. If it is interrupted, run it again. If a `teach` was interrupted before its rule was stored, run that `teach` again. With an index, a command about something else does not finish it. A rule can be taught again by a new command. With `--from alice` it takes only what [came in a file](shared-rule.md#one-number-one-teaching) from Alice.
- `--by` is recorded as given. Nobody checks that name. `--scope` is `kinship_text` unless you set it.
- Exit code 0 means done, 1 refused with a `reason`, 2 malformed. `ask` exits 0 for `answered`, `missing`, `conflict` and `held` alike.

**Under doubt or on hold.** These are two different things, and `ask` names them in two fields:

| Field in `ask` | What it is about | What ends it |
|---|---|---|
| `held` | A **rule under doubt**, because somebody [challenged](#challenge-a-rule) it | Withdrawing the challenge, or a new independent teaching of a provisional rule |
| `on_hold` | A **source on hold**, because its content equals that of a [withdrawn source](#a-copy-of-a-withdrawn-story) | `release` by a person |

### Draft the missing question

When `ask` says `missing`, `draft` prepares one question for a person. It takes the same options as `ask` and changes nothing. Example with an invented family: Dan's mother is Eva, Eva's father is Fred, and no rule joins `mother` and `father`.

```sh
python -B applications/cli/v3.py draft --world world.sqlite3 --question Dan Fred
```

```json
{
  "ask": "What is the father of a mother?",
  "could_settle": {"people": ["Lena", "Omar"], "story": "story-7"},
  "missing_rule": ["mother", "father"],
  "most_frequent": {"missing_rule": ["mother", "father"], "stories": 5},
  "ok": true,
  "op": "draft",
  "question": ["Dan", "Fred"],
  "rivals": [
    {"final_answer": "father", "result": "father"},
    {"final_answer": "grandfather", "result": "grandfather"},
    {"final_answer": "mother", "result": "mother"}
  ],
  "rivals_complete": false,
  "scope": "kinship_text",
  "source": null,
  "status": "drafted",
  "v": 1
}
```

- `rivals` lists every relation name of the confirmed relations and stored rules in the scope, held ones too, in alphabetical order, and what each would make of the final answer. `null` means that it would give no single answer: the question stays open, or two results disagree. None is marked as right. **The right relation may be absent**, because only stored names are listed. `rivals_complete` is therefore always `false`.
- `could_settle` names another story that holds the same two relations in a row, and the two people to ask about. A person still has to check it. The story in question, its renamed copies and any case that uses one of its relations are not offered. If none is left, it is `null` with the reason `no_story_can_settle`.
- `most_frequent` is the plain choice: of the rules missing for this question, the one that occurs in most stored stories. It is shown because the clever choice [did not beat frequency](../../research/records/learn02b/README.md). Unlike LEARN02-B, which counts every occurrence, it counts a rule once per story text, so a renamed copy adds nothing.
- Only confirmed relations count, for the question, the offered story and the frequency.
- `held` appears only when a rule that stands in the way is [under doubt](#challenge-a-rule). `draft` treats such a rule as missing, so it may ask for it. The field shows the rule and who challenged it, in the same form as in `ask`. The status does not change. Repeating the doubted rule is no answer to the question.

| `status` | Meaning |
|---|---|
| `drafted` | One missing rule can complete the answer |
| `no_single_rule` | No single rule can. With the reason `several_rules_needed`, `missing_rules` lists the missing pairs, which can also be alternatives to each other. With `no_path`, a relation is missing and not a rule, or the only path is too long, and then `search_limit` says so. With `conflicting_rules`, one more rule would lead somewhere, but only on top of results that contradict each other, so settle those first. No rivals are given |
| `already_answered`, `conflict` | `ask` has an answer, or the rules disagree. Both commands use the same decision. Nothing is drafted |

The exit code is 0 for each of these. A reworded copy about other names counts as another story.

### Follow one goal

`pursue` joins `ask` and `draft`. Each call takes one step towards an answer and stops. The goal, its budget and its last step stay in the world journal, so a later call goes on where the last one stopped.

```sh
python -B applications/cli/v3.py pursue --world world.sqlite3 --question Dan Fred --budget 2
```

The same command, four times, for the family of the example above. Main fields only:

```
1  {"status": "asked", "ask": "What is the father of a mother?", "missing_rule": ["mother", "father"], "spent": 1}
2  {"status": "waiting", "ask": "What is the father of a mother?", "spent": 1}
   teach --rule mother father grandfather --story story-7 --by Mina
3  {"status": "done", "relation": "grandfather", "spent": 1}
   withdraw --story story-7 --by Mina
4  {"status": "asked", "no_longer_supported": {"relation": "grandfather", "lost": [["mother", "father", "grandfather"]]}, "ask": "What is the father of a mother?", "spent": 2}
```

| `status` | Meaning |
|---|---|
| `done` | The graph has an answer. `facts` and `rules` are those of `ask`, with the state of each rule, and so are `held`, `held_disagrees` and `search_limit` if they are there. An answer on a `provisional` rule counts |
| `asked` | One question for a person, with the fields of `draft`. It costs one unit |
| `waiting` | The question is still open. It is shown again and costs nothing, also when something unrelated was taught |
| `stopped` | With a `reason`: `budget_spent`, `no_path`, `several_rules_needed`, `conflicting_rules` or `conflict`. A later call goes on when the graph has changed |

- `--budget` is the number of questions that the goal may ask **in total**. A later call may give another number. Below what is already spent, the call says `budget_spent` and changes nothing.
- An earlier answer that fell is named in `no_longer_supported` until there is a new one. If the new one differs, `answer_changed` shows both. If the same answer now rests on something else, `support_changed` lists what was lost.
- A rule [under doubt](#challenge-a-rule) counts as missing. `pursue` asks for that pair once, and `held` shows the rule and who challenged it. Teaching the same rule again on the same origin does not close the question.
- A question is closed when a rule for its pair is stored. If that rule is withdrawn later, asking again costs one more unit.
- `pursue` never answers its question and never confirms or teaches. It writes only its own record, and only when the outcome changes. The record is stored before the output is printed, so a stop in between never charges an open question twice.
- If somebody else writes while a call is running, that writer waits, so the question is never charged twice.
- The choice and the budget use the [existing planner](../../core/orchestration/README.md), with one skill: asking a person.

**Limits.** A goal is one question in one direction, with or without `--source`. Two goals that need the same rule each ask once. `--budget` counts questions, not time or tokens. Nobody is contacted: a person has to read the output.

### Withdraw a story or a reference

```sh
python -B applications/cli/v3.py withdraw --world world.sqlite3 --story story-1 --by Mina
```

`confirm` and `teach` bind what they store to the **text** of the story, and not to its name. Two stories with the same text, apart from spacing, have one origin. Withdrawing one of them:

- stops its confirmed relations, those of every renamed copy, and every rule taught on that text;
- lists the other names in `same_origin` and counts what stopped;
- is permanent in that scope. A copy that arrives later can be read, but `confirm`, `teach` and `challenge` refuse it with `source_withdrawn`. They say the same for the old name, whether the text was read again or not. `confirm` needs `--source` for that, otherwise it says `not_found`. For a name that never stood for a story, `teach` says `unknown_story`.

**`read` and `teach` say so beforehand.** If another story in the same scope has the same text, both replies carry `same_text`:

```json
{"same_text": {"names": ["story-1"],
               "note": "\"story-2\" is the same text as \"story-1\": both count once, and withdrawing one withdraws both."}}
```

- The field is missing if there is no other story with this text, or if the text is withdrawn. It is also missing without `--world`, because then nothing is remembered, and in the reply of `read` if the reading was refused as a conflict.
- It changes nothing else in the reply. The rule that two people teach on the two names stays `provisional`, as before.
- It compares the texts themselves. A reworded story is not found, and neither is one from before December 28, 2026. A story that another program bound to the text it was made from is not the same text either, so nothing is said about it.

`withdraw --reference TEXT` does the same for rules taught from a general reference. A rule stays while another teaching supports it, and it is gone with the last one. Afterwards it can be taught again on another story.

#### A copy of a withdrawn story

A renamed copy that `read` stores has the same origin and falls with the story. Another program can also store a story that a participant sent, with [`admit_story`](../../adapters/readers/origins.py) and under an origin of its own. If the text is the same, that source is [on hold](evidence-and-flow.md#copies-on-hold), whether it came before or after the withdrawal. No answer rests on it. `confirm`, `teach` and `challenge` refuse it with `source_on_hold`.

`withdraw` lists in `on_hold` what waits because of it. `ask` lists there **every** such source that concerns the question, also when there is an answer or a conflict. A source concerns the question with a relation on a path between the two people, or with a teaching or a challenge about two relations that meet on such a path:

```json
{"status": "missing", "relation": null,
 "on_hold": [{"origin": "mallory:1", "kind": "story", "names": ["sent"], "supplied_by": ["mallory"],
              "same_content_as": [{"origin": "text:5f1c...", "kind": "story", "names": ["story-1"], "withdrawn_by": ["Mina"]}]}]}
```

The list also names a relation or a rule that waits for another cause, with a `reason` in place of `same_content_as`. No release makes it count:

- It was [made from a record that was taken back](evidence-and-flow.md#made-from-a-record-that-was-taken-back). `made_from` says who took it back.
- It rests on [contents that contradict each other](evidence-and-flow.md#contents-that-contradict-each-other). `made_from` says who supplied them, for an origin with several texts who gave each text and in which records. So the owner can find the wrong one and [remove it](evidence-and-flow.md#contents-that-contradict-each-other).

```json
{"reason": "made from contents that contradict each other",
 "made_from": [{"origin": "story-17", "texts": [
    {"names": ["the letter"], "supplied_by": ["alice"], "records": [{"store": "origins:alice", "record": "5f1c...", "revision": 1}]},
    {"names": ["the letter"], "supplied_by": ["mallory"], "records": [{"store": "origins:mallory", "record": "88ab...", "revision": 1}]}]}]}
```

An answer that rests on such a record becomes `missing`, or it stays with a second support that is sound.

If a source on hold is no copy, a person can release it. The note is required, and both are stored:

```sh
python -B applications/cli/v3.py release --world world.sqlite3 --story sent --by Mina --note "Both own the book"
```

`release` also takes `--reference TEXT`, or `--origin` as `ask` prints it. It refuses with `not_found`, `not_on_hold` or `source_withdrawn`. The two commands answer a repetition differently: releasing a source twice is accepted with `already_released`, and withdrawing a story twice is refused with `not_found`. `draft`, `pursue` and the answers of `read` treat such a source as missing and do not list it. `ask` names it.

When the answer is missing **only** because of a hold, `ask` also says which source the owner could release:

```json
{"release_after_check": ["mallory:1"],
 "hint": "The answer is missing only because of a source on hold: mallory:1. Check first that it is a source of its own and not a copy. Only then can the owner let it count, with release --origin."}
```

- `ask` releases nothing. It tries the release on a copy of the journal in memory, and the file stays as it is. Whether the source is really independent, only a person can check.
- It names only sources on hold, never the origin that was withdrawn.
- It tries the sets of waiting sources by size, the smallest first, and names **one smallest set** that leads to the answer. Another set of the same size can do as well, and `on_hold` lists every source.
- The hint adds "All of them are needed" only if the set has more than one source. No smaller set gives the answer then.
- If two sets lead to different answers, it suggests nothing. It also suggests nothing if no set leads to an answer, for example because something else is missing too or because the rule is under doubt. `on_hold` still lists the sources.
- At most eight sources are tried, so at most 255 sets. One of each kind comes first, so many copies of one rule do not hide another source that is needed. If more than eight could help, the hint says that not all of them were tried, also when it names no source: `12 sources on hold could help, and only 8 of them were tried.` What it suggests then holds for those eight only.
- A set that cannot lead to another answer is not tried. The most work comes from eight sources of which some only contradict: 128 sets took 0.9 seconds in a journal with 66 records and 7.4 seconds with 1,066. If one source is enough and nothing contradicts it, one try is enough.

**Limits.** A reworded or translated copy is a different text, so it counts as another origin and is **not** put on hold. `withdraw --relation` still removes one record only, and a rule taught on that story stays. A story stored before December 28, 2026 has no text digest. Its relations, confirmations and rules are bound when the story is withdrawn, but its renamed copies are not recognized. The first `confirm` or `teach` turns the journal into schema `novoxpert.world.v2`, which older code refuses to open.

### Provisional and confirmed

A rule that rests on one origin is `provisional`. `ask` uses it and says so. A second, independent teaching of the same result makes it `confirmed`.

```sh
python -B applications/cli/v3.py teach --world world.sqlite3 --rule brother daughter niece --story story-1 --by Mina
python -B applications/cli/v3.py teach --world world.sqlite3 --rule brother daughter niece --story story-2 --by Omid
```

`ask` then prints for the rule, beside `taught_by`, `story`, `reference` and `use`:

```json
{"rule": ["brother", "daughter", "niece"],
 "state": "confirmed",
 "origins": [{"story": "story-1", "reference": null, "taught_by": "Mina"},
             {"story": "story-2", "reference": null, "taught_by": "Omid"}]}
```

| `state` | Meaning |
|---|---|
| `provisional` | No two independent teachings support it |
| `confirmed` | Two teachings with different `--by` names and different origins agree, and at least one comes from a story |
| `conflict` | Another result is stored for the same pair, and neither is confirmed or both are. `rivals` lists the other results with their origins. An answer that needs this rule has the status `conflict` |
| `contested` | Printed by `teach` and `receive` only. The new result stands against one confirmed result, and `ask` does not use it |

- **These do not count as a second origin:** a renamed copy ([`teach` names the other story](#withdraw-a-story-or-a-reference)), the same story or reference again, the same person again, a second reference beside a first one, and a story stored before December 28, 2026, which has no text digest.
- **One other result does not silence a confirmed rule.** `ask` still answers with it and lists the other result in `contested_by`.
- **Another result** is stored only when it comes from another person and another origin. Otherwise `teach` refuses it with `another_rule_is_stored`. Withdraw the rule first to correct it.
- **Withdrawing** a story, a reference or the check behind one teaching removes that teaching. A confirmed rule becomes provisional again, and a rule without a teaching is gone.
- **Rules stored earlier** are `provisional`. A second teaching can confirm them. A rule that another program stored without a label has no origins to show.

The state is never stored as a word. It follows from the support sets and the quorum in the [world journal](evidence-and-flow.md#withdrawal-by-origin), through [teachings.py](../../adapters/readers/teachings.py).

**Limits.** `--by` is only a name. The program cannot prove that two names are two people. It cannot recognize a reworded copy either, so one person with two names and two wordings can confirm a rule. Two people can also be wrong in the same way. A record holds at most 64 support sets. With more, `teach` and `withdraw` choose which ones to keep. If someone withdraws checks through the Python interface instead, a rule with many teachings can show as `provisional`, or be missing, until the next `teach`, `withdraw --story` or `withdraw --reference`.

### Challenge a rule

`challenge` says that one stored rule is wrong. It puts the rule under doubt and deletes nothing.

```sh
python -B applications/cli/v3.py challenge --world world.sqlite3 --rule brother daughter niece --story story-3 --by Reza --note "a counterexample"
python -B applications/cli/v3.py withdraw --world world.sqlite3 --challenge brother daughter niece --by Reza
```

| Rule | One challenge | Two independent challenges |
|---|---|---|
| `provisional` | Held | Held |
| `confirmed` | Still answers and lists the challenge in `challenged_by` | Held |

Two challenges are independent under the same conditions as two teachings. No answer rests on a held rule. When only a held rule would answer, `ask` gives no relation:

```json
{"status": "held", "relation": null,
 "held": [{"rule": ["brother", "daughter", "niece"], "state": "provisional", "held": true,
           "origins": [{"story": "story-1", "reference": null, "taught_by": "Mina"}],
           "challenged_by": [{"story": "story-3", "reference": null, "by": "Reza", "note": "a counterexample"}]}]}
```

The entry also has the fields `taught_by`, `story` and `reference` of the first teaching.

#### Which status wins

1. An answer that needs no held rule is given, for example over another path. If the held rule leads to another result and the answer would become a `conflict`, `held_disagrees` names it. If the answer rests on a rule [from a file](shared-rule.md#what-a-received-rule-may-do) while a rule of the owner is under doubt, `held` names that rule beside the answer. Without the challenge, the answer can then become another one.
2. Two results against each other are a `conflict`, also when one of them is held. Doubt about one result does not make its rival right. Only a confirmed result that is not held answers beside a rival. In a conflict, a held rule that has a rival stands in `rules`, marked with `"held": true` and `challenged_by`. One without a rival stands in the field `held`.
3. Otherwise the status is `held`. The field `held` then names the rules under doubt, and `rules` lists the other rules on the way, which are not under doubt. If another rule is missing on the same path too, it is `missing`, and `held` names the rule under doubt.

The output need not show everything that stands in the way. Rules on another path or grouping can matter too.

**A doubt beside an answer.** `held_disagrees` lists only the rules under doubt that would turn the answer into a `conflict` if their challenges were withdrawn. The answer does not use them.

```json
{"status": "answered", "relation": "stranger",
 "held_disagrees": [{"rule": ["brother", "daughter", "niece"], "state": "provisional", "held": true,
                     "challenged_by": [{"story": "story-3", "reference": null, "by": "Reza", "note": null}]}]}
```

- It stands only beside `answered`, and it changes neither the answer nor the exit code. Each entry has the form of `held`, shortened here.
- **`only_with`:** some rules do this only together. Then each of them names the others that it needs, and all their challenges have to be withdrawn. Of these rules `ask` tries only the first six in alphabetical order, so at most 57 sets. With 343 different ways from one person to the other and 12 rules under doubt, that took 0.6 seconds more.
- A rule under doubt that leads to the same result is not listed. Neither is one that a confirmed rule outweighs. If both rules of one pair were confirmed and one of them was refuted, that one is listed, because without its challenges neither outweighs the other.

**What lifts a hold**

- Withdrawing the challenge restores the state from before. `withdraw --challenge` lists the challenges if there are several. Choose with `--record`. `withdraw --story` and `withdraw --reference` take the challenges that rest on that origin with them.
- A new independent teaching confirms a held `provisional` rule, which then answers again. A teaching [from a file](shared-rule.md#what-a-received-rule-may-do) does not lift a hold.
- More teachings do not lift the hold on a `confirmed` rule. A vote between names is not evidence.
- Teaching the rule again does not help, not even after `withdraw --rule`. The challenge belongs to the rule and its result and is remembered.

**Refused with `not_independent`:** a challenge by a person or on an origin that taught the rule, which should use `withdraw` instead, and a teaching by a person or on an origin with a live challenge against the same rule.

`rules()` in [composition.py](../../core/orchestration/composition.py) leaves a held rule out, and `held_rules()` returns it. When a result has a rival, `rules()` keeps both. `settled_answer()` takes no answer from such a pair. `ask`, `read`, `draft` and `question` all decide with it.

**Limits.** One false name can hold every provisional rule. Two false names can silence a confirmed rule until someone withdraws a challenge. In the test with one false checker, simulated and on invented rules, 4 of 8 answers were lost: all 4 from provisional rules and none from confirmed ones. No answer became wrong and no rule changed.

### Install a package of rules

A new journal has no rules. `install` teaches a set that comes with the program. It works offline.

```sh
python -B applications/cli/v3.py install --world world.sqlite3 --package family-rules-1 --by Mina
python -B applications/cli/v3.py install --world world.sqlite3 --package family-rules-1 --by Mina --also usual
```

| Group | Rules | Installed |
|---|---:|---|
| `always` | 38 | By default. No counterexample was found |
| `usual` | 62 | With `--also usual`. **Gives wrong answers in some real families**, for example with half-siblings |
| `never` | 24 | Never. These rules look true and are not |

The [package file](../../applications/cli/data/family-rules-1.json) gives the limits, the counts and a counterexample for each rule. [How it was checked](../../research/benchmarks/family-rules-1/README.md) also measures the effect against an empty journal.

- **The package is the teacher.** `origins` shows `"taught_by": "family-rules-1"` and the reference `family-rules-1: always`. The name given with `--by` is kept in the note. The same package never counts twice, whoever installs it.
- Every rule starts as `provisional`. A person who teaches the same rule on a story confirms it. **Installing is not a check:** a package and a [received rule](shared-rule.md) do not confirm each other, in either order.
- A pair with another stored result is left alone and listed in `skipped`. So is a rule under doubt that somebody else taught.
- **A rule of the package can be [shared](shared-rule.md).** The receiver sees the name of the sender and not the package, because the file does not say who taught a rule. A receiver who has the same package still has one origin. A rule that only came in a file does not keep a rule of the package out.
- Installing again changes nothing, finishes an interrupted installation and brings back single rules that were withdrawn. It does not lift a doubt. `under_doubt` lists the package rules that are held.
- `withdraw --rule brother daughter` removes one rule. `withdraw --reference "family-rules-1: usual"` removes a whole group for good. After that, `install` refuses this version in this scope with `package_withdrawn` and changes nothing. A newer version of the package, or another scope, is the way out. A copy of the withdrawn package that arrives under another origin is [on hold](evidence-and-flow.md#copies-on-hold). The same rule from a person with a story still counts.
- If the package itself is on hold, because a withdrawn source has the same content, `install` refuses with `package_on_hold` until the reference is [released](#a-copy-of-a-withdrawn-story).

### Supplied or transferred

The `use` of a rule tells a supplied answer from a transferred one:

| `use` | Meaning |
|---|---|
| `supplied_for_this_story` | The answer rests on a relation of a story that the rule was taught on, or on the same relation under another story name. It shows storage, not transfer |
| `reused_from_another_story` | None of the relations used belongs to a story that the rule was taught on |
| `general_reference` | Taught from a reference, not from a story |
| `unlabelled` | Stored by another program without a label |
| `received` | All its teachings came [from other people in a file](shared-rule.md) |

The label repeats what the teacher declared. It cannot detect a rule that was taken from the tested story and declared as something else.

### Share a rule with another person

`share` writes one rule into a file, and `receive` shows what such a file would change and stores it with `--accept`. The file format, the effect of a received rule, the takeback and the exact steps for two people are on their own page: [share one rule](shared-rule.md).

## From a reading to the world journal

[`store_reading`](../../adapters/readers/world_bridge.py) admits one record per directed relation. Each record keeps head, relation, tail, span, score as reported, source, region digest, reader version, fingerprint, profile and unresolved mentions. The profile is provenance only: the same relation read again under another profile gives no second record, and the first provenance stays. Different content under the same key is quarantined as a conflict. The state is always `proposed`. Only independent evidence can promote it, for example the [confirm command](#confirm-teach-ask-and-withdraw). A relation with a rival binding is marked `contested` and cannot support a decision. An unusable result stores nothing and returns the reader's status. A reading of code (`py.` and `python_` tasks) also needs [admission](evidence-and-flow.md#admission-in-the-world-journal) before any of its relations can support a decision. Kinship and A3 readings do not. The provider label is copied, so a fixture or parser reading cannot appear as ERGT.

ERGT is the learned route for building directed geometry under study. That is a research role. It does not mean that an install is present, and without one every call above returns `unavailable`.

## The install used so far

Anyone can install the [engine](https://github.com/jalaljafari2009/ERGT). It does not yet include a program that speaks this contract, and it comes without checkpoints or CLUTRR-derived data (CC BY-NC 4.0). A user therefore supplies a trained checkpoint and a small `ergt_reader.py` wrapper.

The owner keeps such a wrapper outside every repository. It verifies the pinned NT3 checkpoint, the frozen `ergt_text` files and the locked runtime against the NT3 protocol digests, without deserializing anything. At the migration it answers `unsupported_task` for every task except `kinship_text`, and `unavailable` with `dependency_missing:torch` for kinship text on a host without PyTorch. The bridge from a region to the NT3 input format is not built.
