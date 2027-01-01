# Share one rule with another person

[ReaderPort](reader-port.md) · [Evidence and flow](evidence-and-flow.md) · [sharing.py](../../adapters/readers/sharing.py) · [Tests](../../tests/integration/test_shared_rule.py)

Alice taught her brain a rule. With one file, Ben's brain can use it too, without trusting it blindly. If Alice takes the rule back, a second file removes it from Ben's brain. A person carries the files. Nothing here opens a network connection.

```sh
python -B applications/cli/v3.py share --world alice.sqlite3 --rule brother daughter niece --as alice --out lesson.json
python -B applications/cli/v3.py receive --world ben.sqlite3 --file lesson.json --from alice
python -B applications/cli/v3.py receive --world ben.sqlite3 --file lesson.json --from alice --accept
python -B applications/cli/v3.py share --world alice.sqlite3 --rule brother daughter niece --as alice --withdraw --out takeback.json
```

- **`share`** prints exactly what is in the file. `--out` also writes it and never overwrites a file. It refuses a rule that is under doubt (`rule_under_doubt`), is in conflict here (`rule_in_conflict`), or came with a number that stands for something else too ([`number_used_twice`](#one-number-one-teaching)).
- **Another result beside the rule** does not stop `share`, as long as `ask` answers with this rule. `share` then tells you which result that is and who gave it, below the content of the file (on standard error). It is not in the file, so the receiver does not learn of it from you. If a result that nobody confirmed could stop `share`, anybody could block you by sending one. The receiver decides on their own evidence anyway.
- **`receive`** shows the rule `before` and `after` and writes nothing. It stores the file only with `--accept`, because a person decides what comes in.
- **`--from`** is the name that Ben knows Alice by. The file must carry the same name, and only the name from the command is stored.
- **`--digits "12345 ..."`** with `receive` stores nothing unless the file has these [30 digits](#compare-by-voice).
- **`--withdraw`** takes back everything that was ever shared of this rule under this name. It also works after the rule is gone from Alice's own brain. `withdraw` reminds her with `takeback_to_send`.

## Compare by voice

Somebody could send Ben a file and write "from alice" on it. With one call the two find out whether Ben has the file that Alice means.

1. Alice runs `share --out lesson.json`. Below the content it prints 30 digits, for example `40718 22957 03316 58124 90063 77245`. She sends the file.
2. Ben runs `receive` without `--accept`. It prints the 30 digits of the file that he has.
3. Ben calls Alice **on a number that he already had**, not on one that came with the file. Alice reads all 30 digits aloud, and Ben compares each one.
4. Ben can also type what he hears. The program then compares and refuses any other file:

```sh
python -B applications/cli/v3.py receive --world ben.sqlite3 --file lesson.json --from alice --digits "40718 22957 03316 58124 90063 77245" --accept
```

- Spaces and dashes do not matter. All 30 digits are needed, because the first few are easy to imitate.
- Digits that come in the same message as the file show nothing. Whoever changed the file can write new digits.
- The digits cover every byte of the file. If a mail program or an editor adds a line end, they differ, although `receive` would still read the file. Ask Alice to send it again, for example in a zip file.
- Every file has digits of its own, so a takeback needs a call too.
- The digits show that both have the same file. They do not show that the rule is true.

The digits are the SHA-256 of the line `novoxpert.file-digits/1`, a line feed and the bytes of the file, as a number, of which the last 30 decimal digits are taken. They are not in the file and not in the journal. The `digest` in the file is something else: it finds a change by accident.

## Sign files (experimental)

Comparing by voice needs a call for every file. With a signature one call is enough for all later files of the same person. This part is an experiment. It ran only on Windows, on one computer, with invented people. Nothing changes for you until you accept a key.

**What a key is.** Alice makes two small files that belong together. With the *private* one she signs. It stays on her computer, and nobody else may ever get it. With the *public* one, whose name ends in `.pub`, others can check what she signed. The program `ssh-keygen` makes the keys and the signatures. It has to be version 8.1 or later. It comes with Windows 10 and 11 as an optional part of the system, and with most Linux and macOS systems. Our program prints the commands for it. It never signs and never opens a private key.

**Once, Alice:**

1. `python -B applications/cli/v3.py key --world alice.sqlite3` prints the command `make_your_own`. She runs it and chooses a passphrase. The key is only for this and lies in her home folder, outside the repository.
2. `python -B applications/cli/v3.py key --world alice.sqlite3 --mine PATH/novox_key.pub` prints 30 `digits` and the command `sign`.
3. She sends Ben the file `novox_key.pub`, without the digits.

**Once, Ben:** he calls Alice **on a number that he already had**. She reads the 30 digits aloud, and he types them:

```sh
python -B applications/cli/v3.py key --world ben.sqlite3 --name alice --file novox_key.pub --digits "12345 12345 12345 12345 12345 12345"
```

The program does not show the digits of the key by itself, because copying them would prove nothing. Digits that came in a message with the key prove nothing either.

**For every file:** Alice runs `share --out lesson.json` and then the command `sign`. It makes `lesson.json.sig`. If it asks "Overwrite", she answers `y`, otherwise the old signature stays. She sends both files. Ben saves them in one folder and uses `receive` as always. It finds the signature by itself.

| Ben reads | Meaning |
|---|---|
| `Signed with the key that you accepted for "alice", and unchanged since.` | The key that he accepted signed this content |
| `Not signed. Only your word says that this comes from "bob".` | He accepted no key for this name |
| `no_signature` | He has a key for this name, and there is no `.sig` beside the file |
| `other_key`, `other_purpose` | The signature names another key or another purpose. Anybody can write that, so it says nothing about who sent it |
| `signature_does_not_fit` | One of the two was changed, they do not belong together, or the file was signed in another form, for example after an editor had saved it |
| `signature_unreadable` | The `.sig` file is no signature |
| `signature_not_checked` | `ssh-keygen` is missing or did not work. Install or repair the OpenSSH client with the means of your system. Never run a program for this that came with a file or that somebody names in a message |
| `other_program` | `--accept` together with `--ssh-keygen`. Only what the program of the system has checked is stored |
| `unusable_name` | The name has a line break, a sign that turns the direction of writing, a character that is unknown here, or nothing visible |
| `unknown_name` | Others have a key and this name has none. Is it really somebody else? |
| `key_accepted_meanwhile` | Another command accepted a key for this name while this one ran. Run it again |

Every row that begins with one word is a refusal. Nothing is stored then, not even a takeback.

- **Names.** `alice`, `Alice` and `alice` with a format character are one name. As soon as one person has a key, `receive` asks about **every** name that has none: is this really somebody else? It names the people with keys and stores the file only with `--another-person`. **If it is the same person, Ben adds nothing** and asks for a file under the known name, signed with that key. He answers once for each name. The answer is stored together with the file and holds only for exactly this spelling. It is not kept if the file brought nothing yet, for example a takeback that arrives before its lesson. If the new person has a key too, `key` asks the same.
- **Why every name.** Two different names can look the same. A letter can come from another alphabet, and a font that does not know a character may draw nothing at all. That depends on the fonts of each computer, so no list of such characters can be complete. The program has a short one, and it only adds a hint to the question: "It looks like alice". Type the name yourself and do not copy it from a message.
- **How a sentence shows a name.** Somebody else chose the name, so it always stands in quotation marks, and the program's own words come first. A name that is not plain ASCII follows a second time with codes, for example `(codes: "<U+0430>lice")`. Blank signs stand there only as codes. Of a long name only the first 30 characters are shown, with the number of those left out.
- **Taking an answer back.** `key` lists these names in `other_people`, each with its command `withdraw --person NAME --by NAME`. It takes back every spelling of this name and says which. Then `receive` asks again. What came under the name stays, and the command lists it.
- **Another program.** With `--ssh-keygen` and a full path you can look at what another `ssh-keygen` says. That is worth only as much as that program, so nothing is stored under a name with a key.
- **What came before the key stays.** `key --name` lists it in `stored_unsigned`, also under names from the short list of look-alikes. All other names without a key follow in `names_without_key`. Ben asks Alice about each one and ends a wrong one with the printed command. `withdraw --from alice --unsigned` leaves her signed rules alone.
- **Signed and unsigned are kept apart.** An unsigned file under Alice's name can neither take back nor contradict a signed teaching by its number. A signed takeback also ends what came unsigned under her name.
- **Two names for one key** are allowed, for example `alice-2` when [a number is used twice](#one-number-one-teaching). They count as one person, and `key` does not ask about such a second name.
- **Where the keys are.** In this one journal, for all its scopes. Another journal does not know them. `receive` says in `keys_known` how many names have one.
- **An older version of this program checks no signature** and cannot read signed teachings correctly. Do not open the journal with it.

**What stays open**

- **A copy can stop a signed rule.** If Ben accepts the same rule from Mallory and then her takeback, Alice's signed rule is on hold, by the rule for [equal copies](evidence-and-flow.md#copies-on-hold). `receive` says so before anything is stored: "This stops a rule signed by "alice"." `ask` names the origin that Ben can release.
- **Replacing or blocking a key is not built.** If Alice loses her key or somebody steals it, tell Ben by phone. He cannot replace it in this journal yet.
- **The signature is not kept.** The journal keeps the key that signed. Whoever wants to check again later has to keep both files.
- **An answer about a name is as good as the person's look.** If Ben says of a name that it is somebody else and later accepts a key for a similar one, `receive` does not ask again about the first. `key` shows it in `names_without_key` at that moment.
- **A signature names no receiver.** A file that Alice signed for Bob is also accepted by Ben.
- **The look and `--accept` each read the file.** If somebody can change it in between, another content is stored than the one that Ben saw. With `--digits` only the file with these digits is stored.
- **A signature does not show** who held the key, when it was made, whether a takeback was held back on the way, or whether the rule is true. It gives a rule no more weight: it is still `provisional`.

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
| `check` | A random number for one teaching. It is made when the teaching is shared for the first time and stays the same when somebody passes the teaching on. A corrected teaching gets a new one |
| `origins` | The digests of the story texts or references behind that teaching. Ben's brain calculates the same digest for the same text, so a story that both know is one origin |
| `digest` | SHA-256 of the rest |

A takeback has the kind `withdrawal` and lists `checks` instead of `teachings`. The bytes are canonical JSON, as in [exchange.py](../../core/orchestration/exchange.py), at most 64 KiB, with at most 64 teachings and 16 origins for each. No other field is allowed.

**Not in the file:** story text, names of stories and people in them, who taught the rule, notes, the text of a reference, paths, and whether the sender calls the rule confirmed. A teaching without a text digest cannot be shared. If it is the only one, `share` says `nothing_to_share`.

| `receive` refuses with | When |
|---|---|
| `changed_file` | The content does not fit its digest, or is written differently, for example with a field given twice |
| `unknown_format`, `unknown_field`, `malformed_file`, `file_too_large`, `not_a_shared_rule` | It is not a file of this form |
| `other_sender`, `other_scope` | The file names another person or scope than the command |
| `other_digits`, `digits_incomplete` | The file does not have the digits typed with `--digits`, or not all 30 were typed |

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

## One number, one teaching

Whoever receives two teachings under one number from one name counts neither (`contradicts_another_file`). So under one name `share` never gives out a number for two teachings. A teaching is the rule with its origins.

- **Alice corrects a rule.** She withdraws `niece`, teaches `cousin` from the same story and shares that. The new rule has a number of its own. Until her takeback of `niece` arrives, Ben has both rules, and they are a `conflict`.
- **Two people send Ben different teachings under one number.** Both count in Ben's brain, because there a number belongs to its sender. But he cannot pass on either: `share` refuses with `number_used_twice`. The refusal names the rules, who sent them, and for each one the command that ends it. Ben asks both people, withdraws the wrong one, and can share the other one.
- **The number already went out under Ben's name for something else.** Then those who received it would not count the second teaching. `share` refuses and prints the command that shares it under another name.

```sh
python -B applications/cli/v3.py withdraw --world ben.sqlite3 --rule mother sister --from cleo --by ben
```

With `--from`, `withdraw --rule` takes only what came in files from this person. What Ben taught himself stays, and so does what others sent. **One exception:** if somebody else sent the same teaching, that copy is on hold until `release --origin`. `withdraw` lists it in `on_hold`.

**The price:** somebody who knows the number of Alice's teaching can keep Ben from passing it on, by sending him something else under the same number. Ben sees this and can end it alone with one command. His own answers do not change.

**Numbers from before.** Before this change, a person who had received two rules under one number lost both answers, also when the sender had only corrected a rule. An earlier version could give out one number for two teachings, and it noted only the first rule. For such a number a takeback ends every rule that may have gone out under it, and `also_taken_back` lists the others. In `takeback_to_send`, `only_if_shared` marks a rule for which it is not known whether it went out. Send that takeback only if you shared the rule. Whoever should keep one of the others gets it again under another name. If this person had that rule before, it is on hold there until `release --origin`.

## Passing on and taking back

- **Passing on.** Ben can share what he received. The file then carries his name and Alice's `check` and origins. In a circle from Alice to Ben to Cleo and back, the rule keeps its one origin.
- **Alice takes back.** Her teaching stops counting. The copy that came through Cleo is equal in content, so it is on hold, and `ask` names it in `on_hold`. If several people sent that copy, `ask` names each of them, also when another rule answers. Ben can let it count again with `release --origin`. If nothing else is missing, `ask` says so, and that he has to check the copy first.
- **Cleo takes back what she passed on.** By the same rule Alice's original is then on hold in Ben's brain, until he releases it.
- **A takeback reaches only the people it is sent to.** If Ben passed the rule on, `receive` reminds him with `takeback_to_send`. Nobody can delete a file that somebody else has kept.
- **Sharing again.** After a takeback Alice can share her own teaching again, with a new `check`. What she only passed on, she cannot share again under the same name.
- **A takeback ends exactly one rule** for the people who receive it, except for [numbers from before](#one-number-one-teaching).

If a command is interrupted, run it again.

## What this does not prove

- **A name is not a proof of identity.** The file itself holds no signature. [One beside it](#sign-files-experimental) is an experiment. The digest finds a change by accident. Somebody who changes a file on purpose can calculate it again. Ben has to know who sent the file, for example because he [compared the 30 digits in a call](#compare-by-voice).
- **A sender can invent origins and checks.** The digest of a story cannot be checked by somebody who does not have the story. That is why received rules never confirm each other.
- **A digest can be tested by guessing.** Whoever has a text, or can guess a very short one, can find out whether its digest is in the file.
- **A reworded story is a new origin,** as everywhere else in this project.
- **The words of the rule and the scope are readable.** Do not share a rule whose words are private.
- **An older version of this program does not know received rules.** It would treat one like a rule of its own, so do not open the journal with it.

## Reused from the exchange module

The canonical bytes, the closed list of fields and the comparison of the publisher come from [exchange.py](../../core/orchestration/exchange.py) and the [proposed claim format](exchange-claim.md). Its `Recipient` is left out, because it allows one active claim at a time and the [world journal](evidence-and-flow.md#who-may-withdraw) already remembers withdrawals in any order. Free text in `evidence` is left out too, because it could carry a story. A `check` for each teaching replaces `lineage` and `revision`.
