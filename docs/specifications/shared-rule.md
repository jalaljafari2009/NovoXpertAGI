# Share one rule with another person

[ReaderPort](reader-port.md) · [Evidence and flow](evidence-and-flow.md) · [sharing.py](../../adapters/readers/sharing.py) · [Tests](../../tests/integration/test_shared_rule.py)

Alice taught her brain a rule. With one file, Ben's brain can use it too, without trusting it blindly. If Alice takes the rule back, a second file removes it from Ben's brain. A person carries the files. Nothing here opens a network connection.

```sh
python -B applications/cli/v3.py share --world alice.sqlite3 --rule brother daughter niece --as alice --out lesson.json
python -B applications/cli/v3.py receive --world ben.sqlite3 --file lesson.json --from alice
python -B applications/cli/v3.py receive --world ben.sqlite3 --file lesson.json --from alice --accept
python -B applications/cli/v3.py share --world alice.sqlite3 --rule brother daughter niece --as alice --withdraw --out takeback.json
```

- **`share`** prints exactly what is in the file. `--out` also writes it and never overwrites a file. It refuses a rule that is under doubt (`rule_under_doubt`) or has a rival here (`rule_in_conflict`).
- **`receive`** shows the rule `before` and `after` and writes nothing. It stores the file only with `--accept`, because a person decides what comes in.
- **`--from`** is the name that Ben knows Alice by. The file must carry the same name, and only the name from the command is stored.
- **`--withdraw`** takes back everything that was ever shared of this rule under this name. It also works after the rule is gone from Alice's own brain. `withdraw` reminds her with `takeback_to_send`.

## Try it with two people

Each person needs Python 3.10 or newer, a copy of this repository, and a terminal in its main folder. No reader is needed, and the stories are invented. The word after `#` says who types the line. Alice sends her two `json` files to Ben in any way she likes. He saves them in the main folder.

```sh
python -B scripts/invented_story.py alice.sqlite3 north  # Alice
python -B applications/cli/v3.py teach --world alice.sqlite3 --rule brother daughter niece --story north --by alice  # Alice
python -B applications/cli/v3.py share --world alice.sqlite3 --rule brother daughter niece --as alice --out lesson.json  # Alice, then sends it
python -B scripts/invented_story.py ben.sqlite3 south  # Ben
python -B applications/cli/v3.py receive --world ben.sqlite3 --file lesson.json --from alice  # Ben looks
python -B applications/cli/v3.py receive --world ben.sqlite3 --file lesson.json --from alice --accept  # Ben stores it
python -B applications/cli/v3.py ask --world ben.sqlite3 --question Gina Iris  # Ben
python -B applications/cli/v3.py share --world alice.sqlite3 --rule brother daughter niece --as alice --withdraw --out takeback.json  # Alice, then sends it
python -B applications/cli/v3.py receive --world ben.sqlite3 --file takeback.json --from alice --accept  # Ben
python -B applications/cli/v3.py ask --world ben.sqlite3 --question Gina Iris  # Ben
```

The first `ask` answers `niece`, marks the rule `provisional` and says "received from alice, waits for a check of your own". The last one answers `missing`. A test runs these ten lines as they stand here, in two folders on one computer. Between two real computers they have not been tried yet.

## The file

```json
{"schema": "novoxpert.shared-rule/1", "kind": "lesson", "publisher": "alice", "scope": "kinship_text",
 "rule": ["brother", "daughter", "niece"],
 "teachings": [{"check": "9c1e...", "origins": ["text:5f1c..."]}],
 "digest": "77ab..."}
```

| Field | Meaning |
|---|---|
| `check` | A random number for one teaching. It is made when the teaching is shared for the first time and stays the same when somebody passes the teaching on |
| `origins` | The digests of the story texts or references behind that teaching. Ben's brain calculates the same digest for the same text, so a story that both know is one origin |
| `digest` | SHA-256 of the rest |

A takeback has the kind `withdrawal` and lists `checks` instead of `teachings`. The bytes are canonical JSON, as in [exchange.py](../../core/orchestration/exchange.py), at most 64 KiB, with at most 64 teachings and 16 origins for each. No other field is allowed.

**Not in the file:** story text, names of stories and people in them, who taught the rule, notes, the text of a reference, paths, and whether the sender calls the rule confirmed. A teaching without a text digest cannot be shared. If it is the only one, `share` says `nothing_to_share`.

| `receive` refuses with | When |
|---|---|
| `changed_file` | The content does not fit its digest, or is written differently, for example with a field given twice |
| `unknown_format`, `unknown_field`, `malformed_file`, `file_too_large`, `not_a_shared_rule` | It is not a file of this form |
| `other_sender`, `other_scope` | The file names another person or scope than the command |

A refused file stores nothing, and the refusal repeats nothing from it.

## What a received rule may do

What Ben's brain concludes from its own evidence stays as it is, whatever arrives and whatever is taken back. A received rule is used only where that gives no answer.

| In Ben's brain | Result |
|---|---|
| No rule of his own | The received rule answers. It is `provisional`, its `use` is `received`, and `origins` names `alice` |
| His own teaching of the same rule, from another person and origin | The rule is `confirmed` |
| A [package](reader-port.md#install-a-package-of-rules) with the same rule, installed before or after | `provisional`. Installing a package checks nothing, so the rule waits until a person teaches it here |
| His own teaching on the same story | Still one origin, so `provisional` |
| The same rule from `alice` and from `cleo` | `provisional`. Two names in two files are easy to make up |
| His own rule with another result | His rule answers and lists hers in `contested_by` |
| Two received rules with different results | `conflict`, until Ben teaches one himself |
| His own rules lead to one answer and hers to another one, over another path | His answer, with `received_disagrees` |
| His own rules are in conflict | A received rule does not settle that |
| His own rule is under doubt | A received rule for the same two relations does not settle that. Over another path a received rule may answer, and `held` then shows the doubt beside the answer |

- **A challenge works as for any rule.** Ben can also challenge a received rule with the story that Alice used.
- **A confirmation that needs a received teaching is weaker.** The state is `confirmed`, but one challenge still puts the rule under doubt, and it does not outweigh another rule of Ben. Otherwise Alice could stop his answer later by taking her teaching back. For that strength he needs two independent teachings of his own.

`teachings` in the output of `receive` counts what became of each teaching:

| Word | Meaning |
|---|---|
| `new`, `already_here` | It counts |
| `withdrawn` | The sender took it back, or Ben withdrew it. The same file does not bring it back |
| `not_here_yet` | A takeback arrived before its lesson. It is remembered |
| `source_withdrawn`, `on_hold` | It rests on a source that was withdrawn here, or [equals one that was](evidence-and-flow.md#copies-on-hold) |
| `your_own` | A teaching from this brain came back in a circle. Nothing is stored |
| `contradicts_another_file` | The same sender used the same `check` for something else. Neither counts |

## Passing on and taking back

- **Passing on.** Ben can share what he received. The file then carries his name and Alice's `check` and origins. In a circle from Alice to Ben to Cleo and back, the rule keeps its one origin.
- **Alice takes back.** Her teaching stops counting. The copy that came through Cleo is equal in content, so it is on hold, and `ask` names it in `on_hold`. If several people sent that copy, `ask` names each of them, also when another rule answers. Ben can let it count again with `release --origin`. If nothing else is missing, `ask` says so, and that he has to check the copy first.
- **Cleo takes back what she passed on.** By the same rule Alice's original is then on hold in Ben's brain, until he releases it.
- **A takeback reaches only the people it is sent to.** If Ben passed the rule on, `receive` reminds him with `takeback_to_send`. Nobody can delete a file that somebody else has kept.
- **Sharing again.** After a takeback Alice can share her own teaching again, with a new `check`. What she only passed on, she cannot share again under the same name.

If a command is interrupted, run it again.

## What this does not prove

- **A name is not a proof of identity, and there is no signature.** The digest finds a change by accident. Somebody who changes a file on purpose can calculate it again. Ben has to know who sent the file. `share` and `receive` both show the `digest`, so the two can compare it over the phone.
- **A sender can invent origins and checks.** The digest of a story cannot be checked by somebody who does not have the story. That is why received rules never confirm each other.
- **A digest can be tested by guessing.** Whoever has a text, or can guess a very short one, can find out whether its digest is in the file.
- **A reworded story is a new origin,** as everywhere else in this project.
- **The words of the rule and the scope are readable.** Do not share a rule whose words are private.
- **An older version of this program does not know received rules.** It would treat one like a rule of its own, so do not open the journal with it.

## Reused from the exchange module

The canonical bytes, the closed list of fields and the comparison of the publisher come from [exchange.py](../../core/orchestration/exchange.py) and the [proposed claim format](exchange-claim.md). Its `Recipient` is left out, because it allows one active claim at a time and the [world journal](evidence-and-flow.md#who-may-withdraw) already remembers withdrawals in any order. Free text in `evidence` is left out too, because it could carry a story. A `check` for each teaching replaces `lineage` and `revision`.
