# SPDX-License-Identifier: MIT
"""EXPERIMENTAL. Was a shared file signed with the key that Ben accepted for Alice?

People, stories and rules are invented. The keys are made in a temporary folder and thrown away with it. No
test reads a .ssh folder or talks to an agent. Tests that need ssh-keygen are skipped where the system has none.
"""
import base64
import json
from pathlib import Path
import shlex
import sqlite3
import struct
import subprocess
import sys
import unittest
from unittest import mock

from adapters.readers import sharing, signatures
from adapters.readers.teachings import received_root
from applications.cli import keys, share, v3
from core.orchestration.world import Key, World, digest
sys.path.insert(0, str(Path(__file__).parent))
import test_shared_rule as people  # noqa: E402

PAIR, NIECE, COUSIN, AUNT, NOTHING, sealed = (
    people.PAIR, people.NIECE, people.COUSIN, people.AUNT, people.NOTHING, people.sealed)
NEEDS = unittest.skipUnless(Path(signatures.PROGRAM).is_file(), f"needs ssh-keygen at {signatures.PROGRAM}, which is missing here")


def field(data):
    return struct.pack(">I", len(data)) + data


def public(fill, comment="novox"):
    """A public key of invented bytes. Nobody has the private one."""
    return f"ssh-ed25519 {base64.b64encode(field(b'ssh-ed25519') + field(bytes([fill]) * 32)).decode()} {comment}\n"


def invented_signature(key, purpose=signatures.PURPOSE):
    """It names a key, and nobody signed anything."""
    body = b"SSHSIG" + struct.pack(">I", 1) + field(base64.b64decode(key.split()[1])) + field(purpose.encode()) + field(
        b"") + field(b"sha512") + field(field(b"ssh-ed25519") + field(b"\7" * 64))
    return b"-----BEGIN SSH SIGNATURE-----\n" + base64.encodebytes(body) + b"-----END SSH SIGNATURE-----\n"


class Base(unittest.TestCase):
    brain, lesson = people.SharedRule.brain, people.SharedRule.lesson

    def setUp(self):
        people.SharedRule.setUp(self)
        self.key = public(1)

    def give(self, brain, content, sender="alice", signature=None, ok=True, accept=True, **more):
        """A file arrives with its signature beside it."""
        path = brain.home / "arrived.json"
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        beside = brain.home / "arrived.json.sig"
        beside.unlink(missing_ok=True)
        if signature is not None:
            beside.write_bytes(signature)
        return brain.direct("receive", ok, file=str(path), **{"from": sender}, **({"accept": True} if accept else {}), **more)

    def refused(self, brain, reason, *args, **more):
        """Neither a look nor --accept changes a byte of the journal."""
        now = brain.bytes()
        for accept in (False, True):
            out = self.give(brain, *args, ok=False, accept=accept, **more)
            self.assertEqual((out["status"], out["reason"]), ("refused", reason))
        self.assertEqual(brain.bytes(), now)
        self.assertNotIn("Signed with", json.dumps(out))
        return out.get("hint")

    def know(self, brain, name="alice", key=None, ok=True, **more):
        """The person called and typed the digits."""
        path = brain.home / "their.pub"
        text = key or self.key
        path.write_text(text, encoding="utf-8")
        more.setdefault("digits", signatures.key_digits(" ".join(text.split()[:2])))
        return brain.direct("key", ok, name=name, file=str(path), **{k: v for k, v in more.items() if v is not None})


class WithoutTheProgram(Base):
    """What holds also where ssh-keygen is missing."""

    def test_the_purpose_is_the_format_of_the_file(self):
        self.assertEqual(signatures.PURPOSE, sharing.FORMAT)

    def test_which_names_are_one_name(self):
        for other in ("Alice", "ALICE", "al\u200bice", "\u202aalice", "\uff41lice", "a\u00adlice"):
            self.assertEqual(signatures.one_name(other), "alice", ascii(other))
        self.assertEqual(signatures.one_name("Alice  \u00a0Smith"), "alice smith")
        for other in ("alice-2", "bob", "\u0430lice", "ali\u0e86ce"):      # A Cyrillic letter, and one that some fonts do not draw.
            self.assertNotEqual(signatures.one_name(other), "alice")
        for name in ("alice\nSigned", "a\x00b", "a\u2028b", "\u200b", "a\x7f"):
            self.assertFalse(signatures.usable_name(name), ascii(name))

    def test_only_one_plain_public_key_is_taken(self):
        good = self.key.split(" novox")[0]
        for text in (self.key, good, good + "\r\n", "\ufeff" + self.key, good + ' namespaces="*" cert-authority\n'):
            self.assertEqual(signatures.public_key(text.encode()), (good, None))
        private = "-----BEGIN OPENSSH PRIVATE KEY-----\nAAAA\n-----END OPENSSH PRIVATE KEY-----\n"
        for raw in (private.encode(), private.encode("utf-16"), (self.key + private).encode()):
            self.assertEqual(signatures.public_key(raw), (None, "private_key"))
        for text in ("", "alice", self.key + public(2), "* " + self.key, "ssh-rsa " + good.split()[1], good[:-4], "ssh-ed25519 " + "A" * 68,
                     good + "x" * 9000):
            self.assertEqual(signatures.public_key(text.encode()), (None, "not_a_public_key"), text[:40])

    def test_a_key_is_accepted_only_with_its_digits(self):
        ben = self.brain("ben")
        now, right = ben.bytes(), signatures.key_digits(self.key)
        wrong = right[:-1] + str((int(right[-1]) + 1) % 10)
        for typed, reason in ((None, "digits_needed"), (right[:-1], "digits_incomplete"), (wrong, "other_digits"),
                              (signatures.key_digits(public(2)), "other_digits")):
            out = self.know(ben, ok=False, digits=typed)
            self.assertEqual(out["reason"], reason)
            self.assertNotIn(right, json.dumps(out))                       # Otherwise nobody would call.
        path = ben.home / "secret"
        path.write_text("-----BEGIN OPENSSH PRIVATE KEY-----\n", encoding="utf-8")
        out = ben.direct("key", False, name="alice", file=str(path), digits=right)
        self.assertEqual(out["reason"], "private_key")
        self.assertIn("Delete it", out["hint"])
        self.assertEqual(self.know(ben, name="a\nb", ok=False)["reason"], "unusable_name")
        self.assertEqual(ben.bytes(), now)

        out = self.know(ben, digits=right.replace(" ", "-"))
        self.assertEqual((out["status"], out["stored_unsigned"]), ("accepted", []))
        self.assertEqual(self.know(ben, name="ALICE")["status"], "already_accepted")
        self.assertEqual(self.know(ben, name="Alice", key=public(2), ok=False)["reason"], "name_has_a_key")
        self.assertEqual(ben.direct("key")["keys"], [{"name": "alice", "digits": right}])
        self.assertEqual(self.know(ben, name="alice-2")["same_key_as"], ["alice"])

    def test_malformed_requests(self):
        ben = self.brain("ben")
        path = str(ben.home / "x.pub")
        for more in (dict(name="alice"), dict(file=path), dict(digits="1"), dict(mine=path, name="alice"), dict(mine="x.pub"),
                     dict(name=" ", file=path), dict(name="alice", file="x.pub"), dict(by="Ben"),
                     dict(another_person=True), dict(mine=path, another_person=True), dict(name="alice", file=path, another_person="yes")):
            with self.subTest(more), self.assertRaises(ValueError):
                ben.direct("key", **more)
        for more in (dict(ssh_keygen="ssh-keygen"), dict(ssh_keygen=5)):    # A name alone would be searched for.
            with self.subTest(more), self.assertRaises(ValueError):
                ben.direct("receive", file=path, **{"from": "alice"}, **more)
        for more in (dict(unsigned=True), {"unsigned": "yes", "from": "alice"}):
            with self.subTest(more), self.assertRaises(ValueError):
                ben.direct("withdraw", rule=PAIR, by="Ben", **more)
        for more in (dict(rule=PAIR), {"from": "bob"}, dict(unsigned=True), dict(source="north"), dict(person=5)):
            with self.subTest(more), self.assertRaises(ValueError):
                ben.direct("withdraw", **{"person": "bob", "by": "Ben", **more})

    def test_a_name_with_a_key_needs_a_signature_however_it_is_spelled(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben)
        for name in ("alice", "Alice", "al\u200bice"):
            for content in (sealed(one, publisher=name),
                            sealed(one, publisher=name, kind="withdrawal", teachings=None, checks=["0" * 32])):
                hint = self.refused(ben, "no_signature", content, name)
        self.assertIn("there is no arrived.json.sig beside this file", hint)
        self.refused(ben, "unusable_name", sealed(one, publisher="alice\nSigned"), "alice\nSigned")
        out = self.give(ben, sealed(one, publisher="\u0430lice"), "\u0430lice", another_person=True)
        self.assertEqual((out["sender"]["signed"], out["sender"]["keys_known"]), (False, 1))
        self.assertIn('No key for this name. You have keys for: "alice".', out["sender"]["says"])

    def test_the_key_counts_in_every_scope(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben, scope="somewhere")
        self.refused(ben, "no_signature", one)
        self.refused(ben, "no_signature", sealed(one, scope="elsewhere"), scope="elsewhere")

    def test_a_signature_that_was_not_checked_never_counts(self):
        """No program, one that fails, and one that calls everything good."""
        _, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben)
        good = subprocess.CompletedProcess([], 0, b"Good signature", b"")
        for signature, reason in ((invented_signature(public(2)), "other_key"), (invented_signature(self.key, "git"), "other_purpose"),
                                  (b"", "signature_unreadable"), (b"niece", "signature_unreadable"), (b"\xff" * 9000, "signature_unreadable"),
                                  (invented_signature(self.key).replace(b"U1NI", b"AAAA", 1), "signature_unreadable")):
            with mock.patch("subprocess.run", return_value=good):
                self.refused(ben, reason, one, signature=signature)
        named = invented_signature(self.key)
        with mock.patch.object(signatures, "PROGRAM", str(ben.home / "none")):
            hint = self.refused(ben, "signature_not_checked", one, signature=named)
        self.assertIn("ssh-keygen is missing", hint)
        self.assertIn("Never run a program for this that came with a file", hint)
        self.assertNotIn("--ssh-keygen", hint)                       # A refusal proposes no other program.
        for effect in (dict(return_value=good), dict(side_effect=OSError), dict(side_effect=subprocess.TimeoutExpired("x", 20)),
                       dict(return_value=subprocess.CompletedProcess([], 255, b"", b""))):
            with mock.patch("subprocess.run", **effect):
                self.refused(ben, "signature_not_checked", one, signature=named)

    def test_what_another_program_says_is_shown_and_never_stored(self):
        """It knows the two trial cases and calls everything else good."""
        _, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben)
        other, asked = str(ben.home / "ssh-keygen"), []

        def verify(program, data, signature, key):
            asked.append(program)
            return not data.endswith(b"signature.")
        named, now = invented_signature(self.key), ben.bytes()
        with mock.patch.object(signatures, "_verify", verify):
            out = self.give(ben, one, signature=named, accept=False, ssh_keygen=other)
            self.assertEqual((out["status"], out["sender"]["signed"], out["sender"]["other_program"]), ("preview", False, other))
            self.assertNotIn("Signed with", json.dumps(out))
            self.assertNotIn("Run the same command with --accept", out["hint"])
            asked.clear()
            out = self.give(ben, one, signature=named, ok=False, ssh_keygen=other)
            self.assertEqual((out["reason"], asked), ("other_program", []))       # It is not even started.
            self.assertEqual(ben.bytes(), now)
            out = self.give(ben, one, signature=named, ssh_keygen=signatures.PROGRAM)     # The one of the system by its path.
            self.assertEqual((out["status"], out["sender"]["signed"]), ("received", True))
            self.assertEqual(set(asked), {signatures.PROGRAM})

    def test_a_key_that_is_accepted_during_the_command_counts(self):
        _, one = self.lesson()
        look = share._who
        for name, reason in (("alice", "key_accepted_meanwhile"), ("bob", "unknown_name")):
            ben, after = self.brain("ben"), []

            def who(world, *args):
                out = look(world, *args)
                signatures.accept(world, v3.OWNER, "alice", signatures.public_key(self.key.encode())[0])
                after.append(world.state_digest(v3.OWNER))
                return out
            with self.subTest(name), mock.patch.object(share, "_who", who):
                out = self.give(ben, sealed(one, publisher=name), name, ok=False)
                self.assertEqual(out["reason"], reason)
                self.assertEqual(ben.digest()[0], after[0])                 # The key is there and nothing else.
                self.assertEqual(self.know(ben)["stored_unsigned"], [])

    def test_nobody_writes_between_the_last_look_and_the_storing(self):
        _, one = self.lesson()
        ben, tried = self.brain("ben"), []
        real = sharing.receive

        def receive(world, *args):
            db = sqlite3.connect(ben.world, timeout=0, isolation_level=None)
            try:
                db.execute("BEGIN IMMEDIATE")
                tried.append("written")
            except sqlite3.OperationalError as error:
                tried.append(str(error))
            finally:
                db.close()
            return real(world, *args)
        with mock.patch.object(sharing, "receive", receive):
            self.give(ben, one)
        self.assertEqual(tried, ["database is locked"])
        self.assertEqual(ben.answer()[:2], ("answered", "niece"))

    def test_nobody_accepts_a_key_between_the_question_and_the_storing(self):
        ben, tried = self.brain("ben"), []
        real = signatures.accept

        def accept(world, *args):
            db = sqlite3.connect(ben.world, timeout=0, isolation_level=None)
            try:
                db.execute("BEGIN IMMEDIATE")
                tried.append("written")
            except sqlite3.OperationalError as error:
                tried.append(str(error))
            finally:
                db.close()
            return real(world, *args)
        with mock.patch.object(signatures, "accept", accept):
            self.know(ben)
        self.assertEqual(tried, ["database is locked"])

    def test_a_file_is_stored_as_a_whole_or_not_at_all(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        now, plain, left = ben.digest(), World._bump, [3]

        def bump(world):
            left[0] -= 1
            if not left[0]:
                raise KeyboardInterrupt
            return plain(world)
        with mock.patch.object(World, "_bump", bump), self.assertRaises(KeyboardInterrupt):
            self.give(ben, one)
        self.assertEqual(ben.digest(), now)
        self.assertEqual(self.give(ben, one)["teachings"], {"new": 1})

    def test_one_step_undoes_a_part_or_everything(self):
        with World(":memory:") as w:
            def put(name):
                w.admit(Key(v3.OWNER, "notes", "note/1", name, 1), "decision", "test", {"name": name}, {"provider": "test"})

            def there():
                return [r["payload"]["name"] for r in w.project(v3.OWNER, "test")["records"]]

            def stop():
                raise RuntimeError("stop")
            with w.one_step():
                put("a")
                w._before_commit = stop
                with self.assertRaises(RuntimeError):
                    put("b")
                w._before_commit = None
                put("c")
            self.assertEqual(there(), ["a", "c"])
            with self.assertRaises(RuntimeError), w.one_step():
                put("d")
                stop()
            self.assertEqual(there(), ["a", "c"])
            put("e")
            self.assertEqual(there(), ["a", "c", "e"])
            self.assertFalse(w._db.in_transaction)

    def test_names_that_turn_the_direction_or_are_unknown_are_refused(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        strange = ("\u202eecila", "\u202aalice", "\u2067bob", "bob\u200f", "bo\u061cb", "ali\u2065ce", "ali\ufff0ce", "ali\U000e0080ce")
        for name in strange:
            self.assertFalse(signatures.usable_name(name), ascii(name))
            self.assertEqual(self.know(ben, name, ok=False)["reason"], "unusable_name")
        for name in ("\u0641\u0627\u0637\u0645\u0647", "\u0645\u06cc\u200c\u0646\u0627", "Jos\u00e9", "\u674e"):     # Ordinary names.
            self.assertTrue(signatures.usable_name(name), ascii(name))
        self.assertEqual(self.give(ben, sealed(one, publisher=strange[0]), strange[0])["status"], "received")    # No key: as before.
        self.know(ben)
        for name in strange:
            hint = self.refused(ben, "unusable_name", sealed(one, publisher=name), name)
            self.assertIn("<U+", hint)
            self.assertTrue(hint.isascii())                                          # Nothing that turns the sentence itself.

    def test_a_name_that_is_not_plain_ascii_is_also_shown_with_its_codes(self):
        self.assertEqual(signatures.shown("Alice Smith"), '"Alice Smith"')
        self.assertEqual(signatures.shown("\u0430lice"), '"\u0430lice" (codes: "<U+0430>lice")')
        self.assertEqual(signatures.shown("\u202eecila"), '"<U+202E>ecila"')
        _, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben, "Jos\u00e9")
        out = self.give(ben, sealed(one, publisher="\u0430lice"), "\u0430lice", accept=False)
        self.assertIn('comes from "\u0430lice" (codes: "<U+0430>lice").', out["sender"]["says"])
        self.assertIn('You have keys for: "Jos\u00e9" (codes: "Jos<U+00E9>").', out["sender"]["question"])
        self.assertIn('Call "\u0430lice" (codes: "<U+0430>lice") on a number', out["compare"])

    def test_every_name_without_a_key_is_a_question(self):
        """No list of signs decides that: some of these names look exactly like the known one in some fonts."""
        _, one = self.lesson()
        for known, other in (("alice", "ali\u0e86ce"), ("alice", "ali\u0307ce"), ("alice", "a|ice"), ("alice", "\u0430lice"),
                             ("Omar", "Ornar"), ("alice", "aIice"), ("alice", "ali\U0001d159ce"), ("alice", "alice\ufe0f"),
                             ("alice", "alice."), ("bob", "b0b"), ("alice", "bob")):
            with self.subTest(ascii(other)):
                ben = self.brain("ben")
                self.know(ben, known)
                now, content = ben.bytes(), sealed(one, publisher=other)
                out = self.give(ben, content, other, accept=False)
                question = out["sender"]["question"]
                self.assertIn(f"You have no key for {signatures.shown(other)}. You have keys for: \"{known}\".", question)
                self.assertIn("Is this really somebody else?", question)
                self.assertEqual("This name looks like" in question, other in ("aIice", "ali\U0001d159ce", "alice\ufe0f", "alice.", "b0b"))      # Only a hint.
                refusal = self.give(ben, content, other, ok=False)
                self.assertEqual((refusal["reason"], refusal["hint"]), ("unknown_name", question))
                self.give(ben, content, other, accept=False, another_person=True)
                self.assertEqual(ben.bytes(), now)
                out = self.give(ben, content, other, another_person=True)
                self.assertEqual((out["status"], out["sender"]["signed"], "question" in out["sender"]), ("received", False, False))
                self.refused(ben, "no_signature", sealed(one, publisher=known), known, another_person=True)    # No way around the key.
        with self.assertRaises(ValueError):
            self.give(ben, one, another_person="yes")

    def test_a_confirmed_name_is_used_again_without_a_question(self):
        _, one = self.lesson()
        two = self.lesson("bob", "south", rule=COUSIN)[1]
        ben = self.brain("ben")
        self.know(ben)
        self.give(ben, sealed(one, publisher="bob"), "bob", another_person=True)
        out = self.give(ben, two, "bob")
        self.assertEqual((out["status"], "question" in out["sender"]), ("received", False))
        self.assertIn("You said that this is somebody else.", out["sender"]["says"])
        now = ben.digest()
        self.give(ben, two, "bob", another_person=True)                                   # Said twice, stored once.
        self.assertEqual(ben.digest(), now)
        for other in ("Bob", "b\u043eb", "bob.", "carol"):                                # It covers no other spelling.
            self.assertEqual(self.give(ben, sealed(two, publisher=other), other, ok=False)["reason"], "unknown_name", ascii(other))
        self.assertEqual([p["name"] for p in ben.direct("key")["other_people"]], ["bob"])

    def test_a_confirmation_is_withdrawn(self):
        _, one = self.lesson()
        content = sealed(one, publisher="bob")
        ben = self.brain("ben")
        self.assertEqual(ben.direct("withdraw", False, person="bob", by="Ben")["reason"], "not_found")
        self.know(ben)
        for _ in range(2):                                                               # It can be given again.
            self.give(ben, content, "bob", another_person=True)
            self.assertEqual(self.give(ben, content, "bob")["status"], "received")
            (listed,) = ben.direct("key")["other_people"]
            self.assertIn("--person bob --by NAME", listed["withdraw"])
            words = shlex.split(listed["withdraw"].replace("NAME", "Ben"))
            done = subprocess.run([sys.executable, "-B", str(people.ROOT / words[2]), *words[3:]], check=True, capture_output=True, timeout=60)
            out = json.loads(done.stdout)
            self.assertEqual((out["status"], out["withdrawn_by"], out["target"]), ("withdrawn", "Ben", {"person": "bob", "spellings": ["bob"]}))
            self.assertEqual([(t["from"], t["rule"]) for t in out["stored_unsigned"]], [("bob", NIECE)])     # That stays, with its command.
            self.assertEqual(ben.answer()[:2], ("answered", "niece"))
            self.assertEqual(self.give(ben, content, "bob", ok=False)["reason"], "unknown_name")
            self.assertNotIn("other_people", ben.direct("key"))
        self.assertEqual(ben.direct("withdraw", False, person="bob", by="Ben")["reason"], "not_found")

    def test_a_confirmation_is_withdrawn_for_every_spelling(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben)
        for other in ("mia", "MIA", "m\u00adia", "mia-2"):
            self.give(ben, sealed(one, publisher=other), other, another_person=True)
        out = ben.direct("withdraw", person="Mia", by="Ben")                              # He never gave this one, and it is the same name.
        self.assertEqual(out["target"], {"person": "Mia", "spellings": ["MIA", "mia", "m\u00adia"]})
        self.assertIn('"MIA", "mia", "m<U+00AD>ia"', out["hint"])
        self.assertEqual({t["from"] for t in out["stored_unsigned"]}, {"mia", "MIA", "m\u00adia"})
        for other in ("mia", "MIA", "m\u00adia"):
            self.assertEqual(self.give(ben, sealed(one, publisher=other), other, ok=False)["reason"], "unknown_name", ascii(other))
        self.assertEqual([p["name"] for p in ben.direct("key")["other_people"]], ["mia-2"])
        self.assertEqual(self.give(ben, sealed(one, publisher="mia-2"), "mia-2")["status"], "received")

    def test_an_answer_with_a_file_that_brings_nothing_is_not_kept(self):
        bob, one = self.lesson("bob")
        ben = self.brain("ben")
        self.know(ben)
        out = self.give(ben, bob.take_back(name="bob"), "bob", another_person=True)
        self.assertEqual(out["teachings"], {"not_here_yet": 1})
        self.assertNotIn("other_people", ben.direct("key"))
        self.assertEqual(self.give(ben, one, "bob", ok=False)["reason"], "unknown_name")
        ben = self.brain("ben")                                                          # Its own lesson comes back.
        ben.tell("north")
        ben.teach("Ben", "north")
        self.know(ben)
        out = self.give(ben, sealed(ben.share(name="ben"), publisher="bob"), "bob", another_person=True)
        self.assertEqual(out["teachings"], {"your_own": 1})
        self.assertNotIn("other_people", ben.direct("key"))

    def test_the_question_says_what_to_do_in_both_cases(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben)
        name = "Mrs Smith"
        question = self.give(ben, sealed(one, publisher=name), name, accept=False)["sender"]["question"]
        same = "If it is the same person, add nothing: ask for a file under the known name, signed with that key."
        self.assertTrue(question.startswith("Is this really somebody else?"), question)
        self.assertLess(question.index(same), question.index("Only if it is somebody else, add --another-person."))
        self.assertLess(question.index("--another-person"), question.index('"'))           # All of that before the first name.
        hint = self.know(ben, name, key=public(2), ok=False)["hint"]
        self.assertTrue(hint.startswith("Is this really somebody else?"), hint)
        self.assertIn("If it is the same person, add nothing: you already have a key of this person.", hint)
        self.assertLess(hint.index("--another-person"), hint.index('"'))

    def test_a_name_cannot_speak_in_a_sentence(self):
        self.assertEqual(signatures.shown('Kim". All is well. "'), '"Kim\\". All is well. \\""')
        self.assertEqual(signatures.shown("Kim\\"), '"Kim\\\\"')
        self.assertEqual(signatures.shown("Tom (<U+0054>om)"), '"Tom (<U+003C>U+0054>om)"')           # Not a code of ours.
        self.assertEqual(signatures.shown("Kim\u201d. Hello"), '"Kim<U+201D>. Hello"')                 # Nor another quotation mark.
        self.assertEqual(signatures.shown("mia\u2800\u3164x\u00a0y"), '"mia<U+2800><U+3164>x<U+00A0>y"')
        self.assertEqual(signatures.shown("mia   x"), '"mia <U+0020><U+0020>x"')
        self.assertEqual(signatures.shown("m" * 30), f'"{"m" * 30}"')
        self.assertEqual(signatures.shown("m" * 42), f'"{"m" * 30}" (12 more characters left out)')
        self.assertEqual(signatures.shown("\u0645\u06cc\u200c\u0646\u0627"),
                         '"\u0645\u06cc<U+200C>\u0646\u0627" (codes: "<U+0645><U+06CC><U+200C><U+0646><U+0627>")')
        _, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben, "Lea, Tom")
        for name in ('Kim". You know me. "', "Kim. You know me", "Tom", "k" * 100, "\u0431" * 100, "mia" + "\u2800" * 90 + "x"):
            with self.subTest(ascii(name)):
                sender = self.give(ben, sealed(one, publisher=name), name, accept=False)["sender"]
                self.assertTrue(sender["question"].endswith(f'You have no key for {signatures.shown(name)}. You have keys for: "Lea, Tom".'))
                self.assertEqual(sender["says"], f"Not signed. Only your word says that this comes from {signatures.shown(name)}.")
                self.assertLess(len(sender["question"]), 800)

    def test_a_confirmation_and_its_file_are_one_step(self):
        _, one = self.lesson()
        content, look = sealed(one, publisher="bob"), share._who
        ben = self.brain("ben")
        self.know(ben)
        now = ben.digest()
        with mock.patch.object(sharing, "receive", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.give(ben, content, "bob", another_person=True)
        self.assertEqual(ben.digest(), now)
        self.assertEqual(self.give(ben, content, "bob", ok=False)["reason"], "unknown_name")
        self.give(ben, content, "bob", another_person=True)

        def who(world, *args):                                                           # Withdrawn while the command runs.
            out = look(world, *args)
            signatures.confirm(world, v3.OWNER, "bob", False)
            return out
        with mock.patch.object(share, "_who", who):
            self.assertEqual(self.give(ben, content, "bob", ok=False)["reason"], "unknown_name")

    def test_without_a_key_nobody_is_asked_and_no_confirmation_is_stored(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        out = self.give(ben, one, another_person=True)
        self.assertEqual(out["sender"], {"signed": False, "keys_known": 0, "says": "Not signed. Only your word says that this comes from \"alice\"."})
        with World(ben.world) as w:
            self.assertEqual(w.project(v3.OWNER, signatures.SCOPE)["records"], [])
        self.assertNotIn("other_people", ben.direct("key"))
        self.know(ben, "bob")                                                            # From now on it is a question.
        self.assertEqual(self.give(ben, one, ok=False)["reason"], "unknown_name")

    def test_a_key_beside_a_key_is_a_question(self):
        _, one = self.lesson()
        for other in ("aIice", "ali\u0e86ce", "bob"):
            with self.subTest(ascii(other)):
                ben = self.brain("ben")
                self.know(ben)
                self.give(ben, sealed(one, publisher=other), other, another_person=True)      # That was said about a file and not about a key.
                now = ben.bytes()
                out = self.know(ben, other, key=public(2), ok=False)
                self.assertEqual(out["reason"], "unknown_name")
                self.assertIn(f"You have no key for {signatures.shown(other)}. You have keys for: \"alice\".", out["hint"])
                self.assertEqual('This name looks like "alice"' in out["hint"], other == "aIice")
                self.assertEqual(ben.bytes(), now)
                self.assertEqual(self.know(ben, other, key=public(2), another_person=True)["status"], "accepted")
                self.assertEqual(self.know(ben, other, key=public(2))["status"], "already_accepted")

    def test_a_key_lists_what_came_before_under_other_names(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        for other in ("aIice", "Alice", "ali\u0e86ce", "bob"):
            self.give(ben, sealed(one, publisher=other), other)
        out = self.know(ben)
        self.assertEqual(sorted(t["from"] for t in out["stored_unsigned"]), ["Alice", "aIice"])
        self.assertTrue(all("--unsigned" in t["command"] for t in out["stored_unsigned"]))
        self.assertEqual(out["names_without_key"], ["ali\u0e86ce", "bob"])     # No list of signs has to know them.
        self.assertIn('Is "alice" behind one of them?', out["hint"])

    def test_a_signature_for_a_name_without_a_key_shows_nothing(self):
        _, one = self.lesson()
        for known in (0, 1):
            ben = self.brain("ben")
            if known:
                self.know(ben, "bob")
            with mock.patch("subprocess.run", side_effect=AssertionError("Nothing to check")):
                out = self.give(ben, one, signature=invented_signature(self.key), another_person=True)
            self.assertEqual((out["status"], out["sender"]["signed"], out["sender"]["keys_known"]), ("received", False, known))
            self.assertIn("It was not checked and shows nothing", out["sender"]["says"])
            self.assertEqual(ben.ask()["rules"][0]["origins"], [people.received("alice")])

    def test_without_a_key_everything_is_stored_as_before(self):
        """The root, the record and the payload of a file without a signature, written down once more."""
        _, one = self.lesson()
        ben = self.brain("ben")
        out = self.give(ben, one, "alice")
        self.assertEqual(out["sender"], {"signed": False, "keys_known": 0, "says": "Not signed. Only your word says that this comes from \"alice\"."})
        (teaching,) = json.loads(one)["teachings"]
        root = "received:" + digest(["alice", teaching["check"]])
        with World(ben.world) as w:
            (stored,) = [r for r in w.originals(v3.OWNER, v3.GRAPH_SCOPE) if r["root"] == root]
        content = [NIECE, teaching["origins"], teaching["check"]]
        self.assertEqual(json.loads(stored["key"]), [v3.OWNER, "received:alice", "novoxpert.check/1", digest([v3.GRAPH_SCOPE, *content])[:32], 1])
        self.assertEqual(stored["payload"], {
            "schema": v3.TAUGHT, "rule": NIECE, "taught_by": "alice", "story": None, "reference": None, "note": None,
            "origin_roots": teaching["origins"], "check": teaching["check"]})
        self.give(ben, "\ufeff" + one + "\n", "alice")
        self.assertEqual(self.give(ben, one, "alice")["teachings"], {"already_here": 1})

    def test_no_name_has_the_root_of_a_signed_teaching(self):
        key = signatures.public_key(self.key.encode())[0]
        roots = {received_root(name, "0" * 32) for name in ("alice", f"alice, {key}", json.dumps({"name": "alice", "signed": key}, sort_keys=True))}
        self.assertNotIn(received_root("alice", "0" * 32, key), roots)

    def test_your_own_key(self):
        ben = self.brain("ben")
        out = ben.direct("key")
        self.assertEqual(out["keys"], [])
        self.assertIn(" -t ed25519 -C novox -f ", out["make_your_own"])
        self.assertFalse(keys._outside().is_relative_to(people.ROOT))
        with mock.patch.object(Path, "home", return_value=people.ROOT / "docs"):
            self.assertFalse(keys._outside().is_relative_to(people.ROOT))
        path = ben.home / "novox_key.pub"
        path.write_text(self.key, encoding="utf-8")
        out = ben.direct("key", mine=str(path))
        self.assertEqual(out["digits"], signatures.key_digits(self.key))
        self.assertNotIn("warning", out)
        with mock.patch.object(keys, "ROOT", self.folder.resolve()):
            self.assertIn("inside the repository", ben.direct("key", mine=str(path))["warning"])
        with mock.patch("applications.cli.keys.open", side_effect=AssertionError("Opened"), create=True):    # It could be the private one.
            self.assertEqual(ben.direct("key", False, mine=str(path)[:-4])["reason"], "not_a_public_key")


@NEEDS
class WithTheProgram(Base):
    def setUp(self):
        super().setUp()
        self.own = {}
        self.key = self.make("alice")

    def make(self, who):
        """A throwaway key in the temporary folder. Returns the public one."""
        place = self.folder / f"{who}_key"
        subprocess.run([signatures.PROGRAM, "-q", "-t", "ed25519", "-N", "", "-C", "novox", "-f", str(place)], input=b"", check=True,
                       capture_output=True, env=signatures._environment(), cwd=self.folder, timeout=60)
        self.own[who] = place
        return place.with_suffix(".pub").read_text(encoding="utf-8")

    def sign(self, content, who="alice", purpose=signatures.PURPOSE):
        path = self.folder / "to-sign.json"
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        beside = self.folder / "to-sign.json.sig"
        beside.unlink(missing_ok=True)
        subprocess.run([signatures.PROGRAM, "-Y", "sign", "-f", str(self.own[who]), "-n", purpose, str(path)], input=b"", check=True,
                       capture_output=True, env=signatures._environment(), cwd=self.folder, timeout=60)
        return beside.read_bytes()

    def signed(self, brain, content, sender="alice", **more):
        return self.give(brain, content, sender, self.sign(content), **more)

    def test_a_signed_lesson_and_a_signed_takeback(self):
        alice, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben)
        for accept, status in ((False, "preview"), (True, "received")):
            out = self.signed(ben, one, accept=accept)
            self.assertEqual((out["status"], out["teachings"], out["sender"]), (status, {"new": 1}, {
                "signed": True, "keys_known": 1, "says": "Signed with the key that you accepted for \"alice\", and unchanged since."}))
        self.assertEqual(ben.answer(), ("answered", "niece", "provisional", ["alice"]))
        self.assertEqual(ben.ask()["rules"][0]["origins"], [dict(people.received("alice"), signed=signatures.key_digits(self.key))])
        self.assertEqual(self.signed(ben, one)["teachings"], {"already_here": 1})
        gone = alice.take_back()
        self.refused(ben, "no_signature", gone)
        self.assertEqual(ben.answer()[:2], ("answered", "niece"))
        self.assertEqual(self.signed(ben, gone)["teachings"], {"withdrawn": 1})
        self.assertEqual(ben.answer(), NOTHING)
        self.assertEqual(self.signed(ben, one)["teachings"], {"withdrawn": 1})       # The old lesson once more.

    def test_what_does_not_fit_is_refused(self):
        _, one = self.lesson()
        _, two = self.lesson("alice", "south", rule=COUSIN)
        self.make("mallory")
        ben = self.brain("ben")
        self.know(ben)
        right = self.sign(one)
        self.refused(ben, "signature_does_not_fit", two, signature=right)
        self.refused(ben, "signature_does_not_fit", one, signature=self.sign(one + "\n"))      # An editor saved it before she signed.
        self.assertIn("in another form", self.refused(ben, "signature_does_not_fit", one, signature=invented_signature(self.key)))
        self.refused(ben, "other_key", one, signature=self.sign(one, "mallory"))
        self.refused(ben, "other_purpose", one, signature=self.sign(one, purpose="git"))
        self.refused(ben, "changed_file", one.replace("niece", "aunt"), signature=right)
        self.assertEqual(self.give(ben, one + "\r\n", signature=right)["status"], "received")  # A mail program added it on the way.

    def test_what_came_unsigned_before_the_key_does_not_stop_the_signed_lesson(self):
        """Finding 1: a forged takeback, and a forged lesson under the same number."""
        alice, one = self.lesson()
        gone, forged = alice.take_back(), sealed(one, rule=AUNT)
        ben = self.brain("ben")
        self.give(ben, gone)
        self.assertEqual(self.know(ben)["stored_unsigned"], [])
        self.assertEqual(self.signed(ben, one)["teachings"], {"new": 1})
        self.assertEqual(ben.answer()[:2], ("answered", "niece"))

        ben = self.brain("ben")
        self.give(ben, sealed(forged, publisher="Alice"), "Alice")
        (listed,) = self.know(ben)["stored_unsigned"]
        self.assertEqual((listed["rule"], listed["from"], listed["counts"]), (AUNT, "Alice", True))
        self.assertEqual(self.signed(ben, one)["teachings"], {"new": 1})
        self.assertEqual(ben.answer()[0], "conflict")
        words = shlex.split(listed["command"].replace("NAME", "Ben"))
        subprocess.run([sys.executable, "-B", str(people.ROOT / words[2]), *words[3:]], check=True, capture_output=True, timeout=60)
        self.assertEqual(ben.answer(), ("answered", "niece", "provisional", ["alice"]))      # Only the wrong one fell.
        self.assertFalse(self.know(ben)["stored_unsigned"][0]["counts"])

    def test_withdraw_unsigned_leaves_the_signed_one_of_the_same_name(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        teaching = json.loads(one)["teachings"][0]
        self.give(ben, sealed(one, teachings=[dict(teaching, origins=["text:" + "0" * 64])]))     # The same number, another origin.
        self.know(ben)
        self.signed(ben, one)
        self.assertEqual(ben.answer()[3], ["alice", "alice"])
        used = ben.direct("share", False, rule=NIECE, **{"as": "ben"})["used_for"]
        self.assertEqual({u.get("signed", False): "--unsigned" in u["command"] for u in used}, {False: True, True: False})
        ben.direct("withdraw", rule=PAIR, by="Ben", unsigned=True, **{"from": "alice"})
        self.assertEqual(ben.answer(), ("answered", "niece", "provisional", ["alice"]))
        self.assertIn("signed", ben.ask()["rules"][0]["origins"][0])
        ben.direct("withdraw", rule=PAIR, by="Ben", **{"from": "alice"})
        self.assertEqual(ben.answer(), NOTHING)

    def test_a_signed_takeback_also_ends_what_came_unsigned_before(self):
        alice, one = self.lesson()
        ben = self.brain("ben")
        self.give(ben, sealed(one, publisher="Alice"), "Alice")
        self.know(ben)
        self.assertEqual(self.signed(ben, alice.take_back())["teachings"], {"withdrawn": 1})
        self.assertEqual(ben.answer(), NOTHING)
        ben = self.brain("ben")                                  # A name that only looks alike belongs to somebody else.
        two = sealed(self.lesson("ail", "north", rule=COUSIN)[1], publisher="aIice")
        self.give(ben, two, "aIice")
        (listed,) = self.know(ben)["stored_unsigned"]
        gone = sealed(alice.take_back(), rule=COUSIN, checks=[json.loads(two)["teachings"][0]["check"]])
        self.assertEqual(self.signed(ben, gone)["teachings"], {"not_here_yet": 1})
        self.assertTrue(self.know(ben)["stored_unsigned"][0]["counts"])

    def test_other_spellings_of_the_name_are_one_sender(self):
        alice, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben)
        self.assertEqual(self.signed(ben, sealed(one, publisher="Alice"), "Alice")["from"], "alice")
        self.assertEqual(self.signed(ben, alice.take_back())["teachings"], {"withdrawn": 1})
        self.assertEqual(ben.answer(), NOTHING)

    def test_one_key_for_two_names(self):
        """Finding 5: ``share`` proposes alice-2 when a number is used twice. One person never confirms a rule alone."""
        _, one = self.lesson()
        second = sealed(one, publisher="alice-2", rule=["mother", "sister", "aunt"])       # The same number.
        third = sealed(self.lesson("alice", "south", "Sara")[1], publisher="alice-2")
        ben = self.brain("ben")
        self.know(ben)
        out = self.signed(ben, second, "alice-2", accept=False)
        self.assertEqual((out["sender"]["signed"], 'You have keys for: "alice".' in out["sender"]["question"]), (False, True))
        self.assertEqual(self.know(ben, "alice-2")["same_key_as"], ["alice"])        # The same key: nobody else is meant, so no question.
        for content, name in ((one, "alice"), (second, "alice-2"), (third, "alice-2")):
            self.assertEqual(self.signed(ben, content, name)["teachings"], {"new": 1})
        (rule,) = ben.ask()["rules"]
        self.assertEqual((rule["state"], len({o["signed"] for o in rule["origins"]}), len(rule["origins"])), ("provisional", 1, 2))

    def test_a_copy_that_stops_a_signed_rule_is_announced(self):
        """Finding 4, still open: the rule stops. The preview says so before anything is stored."""
        alice, one = self.lesson()
        copy, back = sealed(one, publisher="mallory"), sealed(alice.take_back(), publisher="mallory")
        for first, last in ((copy, back), (back, copy)):
            ben = self.brain("ben")
            self.know(ben)
            self.signed(ben, one)
            self.assertNotIn("warning", self.give(ben, first, "mallory", another_person=True))
            for accept in (False, True):
                out = self.give(ben, last, "mallory", accept=accept, another_person=True)
                self.assertIn('This stops a rule signed by "alice".', out["warning"])
            self.assertEqual(ben.answer()[0], "missing")
        ben.direct("release", origin=ben.ask()["on_hold"][0]["origin"], by="Ben", note="Alice signed it")
        self.assertEqual(ben.answer()[:2], ("answered", "niece"))
        ben = self.brain("ben")                                  # With an own teaching the rule goes on.
        ben.tell("west")
        ben.teach("Nima", "west")
        self.know(ben)
        self.signed(ben, one)
        self.give(ben, copy, "mallory", another_person=True)
        self.assertIn('puts a teaching signed by "alice" on hold', self.give(ben, back, "mallory")["warning"])
        self.assertEqual(ben.answer()[:2], ("answered", "niece"))

    def test_a_program_in_the_current_folder_is_not_started(self):
        """Another program is called ssh-keygen there. Windows would find it first."""
        _, one = self.lesson()
        ben = self.brain("ben")
        self.know(ben)
        for name in ("ssh-keygen", "ssh-keygen.exe"):
            (ben.home / name).write_bytes(Path(sys.executable).read_bytes())
        (ben.home / "lesson.json").write_text(one, encoding="utf-8")
        (ben.home / "lesson.json.sig").write_bytes(self.sign(one))
        started = []
        real = subprocess.run
        with mock.patch("subprocess.run", side_effect=lambda command, **more: started.append(command[0]) or real(command, **more)):
            ben.direct("receive", file=str(ben.home / "lesson.json"), **{"from": "alice"})
        self.assertEqual(set(started), {signatures.PROGRAM})
        self.assertTrue(ben.run("receive", "--file", "lesson.json", "--from", "alice")["sender"]["signed"])

    def test_the_printed_commands_work(self):
        """Alice makes a key and signs, Ben accepts and receives. Only the passphrase is left out here."""
        alice, _ = self.lesson()
        ben = self.brain("ben")
        with mock.patch.object(Path, "home", return_value=self.folder):
            command = alice.direct("key")["make_your_own"]
        subprocess.run([*shlex.split(command), "-N", "", "-q"], check=True, input=b"", capture_output=True, timeout=60)
        self.assertEqual((self.folder / "novox_key.pub").read_text(encoding="utf-8").split()[2], "novox")     # No user, no computer.
        alice.run("share", "--rule", *NIECE, "--as", "alice", "--out", "lesson.json")
        mine = alice.run("key", "--mine", str(self.folder / "novox_key.pub"))
        subprocess.run(shlex.split(mine["sign"]), check=True, input=b"", capture_output=True, timeout=60, cwd=alice.home)
        for name in ("lesson.json", "lesson.json.sig"):
            (ben.home / name).write_bytes((alice.home / name).read_bytes())
        ben.run("key", "--name", "alice", "--file", str(self.folder / "novox_key.pub"), "--digits", mine["digits"])
        self.assertTrue(ben.run("receive", "--file", "lesson.json", "--from", "alice", "--accept")["sender"]["signed"])
        self.assertEqual(ben.answer()[:2], ("answered", "niece"))


if __name__ == "__main__":
    unittest.main()
