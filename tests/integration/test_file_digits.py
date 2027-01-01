# SPDX-License-Identifier: MIT
"""Two people compare a file by voice: 30 digits of its exact bytes. Everything here is invented."""
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import unittest
from unittest import mock

from adapters.readers.digits import digits
sys.path.insert(0, str(Path(__file__).parent))
import test_shared_rule as people  # noqa: E402

NIECE, sealed = people.NIECE, people.sealed

FORM = r"\d{5}( \d{5}){5}"


class FileDigits(unittest.TestCase):
    setUp, brain, lesson = people.SharedRule.setUp, people.SharedRule.brain, people.SharedRule.lesson

    def receive(self, brain, content, ok=True, **more):
        path = brain.home / "arrived.json"
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return brain.direct("receive", ok, file=str(path), **{"from": "alice"}, **more)

    def test_the_digits_are_worked_out_as_the_page_says(self):
        """Written down once more without the code of the program, with a fixed example."""
        for data in (b"", b"niece", bytes(range(256))):
            number = int(sha256(b"novoxpert.file-digits/1\n" + data).hexdigest(), 16)
            self.assertEqual(digits(data).replace(" ", ""), str(number)[-30:])
            self.assertRegex(digits(data), "^" + FORM + "$")
        self.assertEqual(digits(b"niece"), "22028 06785 31981 13068 10698 83046")
        self.assertNotIn(digits(b"niece")[:5], str(int(sha256(b"niece").hexdigest(), 16)))

    def test_zeros_in_front_are_kept(self):
        data = next(d for d in (str(i).encode() for i in range(1000)) if digits(d).startswith("00"))
        self.assertRegex(digits(data), "^" + FORM + "$")

    def test_both_commands_print_the_same_digits(self):
        alice, ben = self.brain("alice"), self.brain("ben")
        alice.tell("north")
        alice.teach("Omid", "north")
        path = str(ben.home / "lesson.json")
        alice.run("share", "--rule", *NIECE, "--as", "alice", "--out", path)
        read_aloud = re.search(FORM, alice.said).group()
        for more in ((), ("--accept",)):
            out = ben.run("receive", "--file", path, "--from", "alice", *more)
            self.assertEqual(out["digits"], read_aloud)
            self.assertIn('Call "alice" on a number that you already had', out["compare"])
        out = ben.run("receive", "--file", path, "--from", "alice", "--digits", read_aloud, "--accept")
        self.assertEqual((out["status"], out["digits"]), ("received", read_aloud))
        self.assertIn("digits that you typed", out["compare"])
        self.assertNotIn(read_aloud, (ben.home / "lesson.json").read_text())       # The file has the same form as before.

    def test_without_out_the_person_reads_that_the_digits_belong_to_the_written_file(self):
        alice, one = self.lesson()
        alice.run("share", "--rule", *NIECE, "--as", "alice")
        self.assertIn("the file that --out writes are " + digits(one.encode()), alice.said)

    def test_other_digits_store_nothing(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        forged = sealed(one, rule=[*NIECE[:2], "aunt"])
        meant, now = digits(one.encode()), ben.bytes()
        wrong_end = meant[:-1] + str((int(meant[-1]) + 1) % 10)
        for content, typed in ((forged, meant), (one, wrong_end), (one, str((int(meant[0]) + 1) % 10) + meant[1:])):
            for more in ({}, {"accept": True}):
                out = self.receive(ben, content, ok=False, digits=typed, **more)
                self.assertEqual(out["reason"], "other_digits")
                self.assertNotIn(digits(content.encode()), json.dumps(out))     # Nothing to copy instead of a call.
        self.assertEqual(ben.bytes(), now)

    def test_spaces_and_dashes_do_not_matter_but_the_number_of_digits_does(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        meant, now = digits(one.encode()), ben.bytes()
        for typed in ("", meant[:-1], meant + "0", meant[:5], meant.replace(meant[0], "x", 1), "-" * 30):
            for more in ({}, {"accept": True}):
                self.assertEqual(self.receive(ben, one, ok=False, digits=typed, **more)["reason"], "digits_incomplete")
        self.assertEqual(ben.bytes(), now)
        persian = "".join(chr(0x06F0 + int(c)) if c.isdigit() else c for c in meant)
        for typed in (meant, meant.replace(" ", ""), meant.replace(" ", "-"), meant.replace(" ", " \u2013 "), f"  {meant} ", persian):
            self.assertEqual(self.receive(ben, one, digits=typed)["status"], "preview")
        with self.assertRaises(ValueError):
            self.receive(ben, one, digits=5)

    def test_a_line_end_that_was_added_gives_other_digits(self):
        """Without the option such a file is read as before."""
        _, one = self.lesson()
        ben = self.brain("ben")
        self.assertEqual(self.receive(ben, one + "\n", ok=False, digits=digits(one.encode()))["reason"], "other_digits")
        out = self.receive(ben, one + "\n")
        self.assertEqual((out["status"], out["digits"]), ("preview", digits(one.encode() + b"\n")))

    def test_the_file_is_read_once(self):
        """Somebody changes the file while the program runs. What is compared is what is stored."""
        _, one = self.lesson()
        ben = self.brain("ben")
        forged = sealed(one, rule=[*NIECE[:2], "aunt"]).encode()
        contents = [one.encode(), forged, forged]
        opened = mock.Mock(side_effect=lambda *_: io.BytesIO(contents.pop(0)))
        with mock.patch("applications.cli.share.open", opened, create=True), \
                mock.patch("pathlib.Path.read_bytes", lambda _: contents.pop(0)):
            out = self.receive(ben, one, digits=digits(one.encode()), accept=True)
        self.assertEqual((opened.call_count, len(contents), out["digits"]), (1, 2, digits(one.encode())))
        self.assertEqual(ben.answer()[:2], ("answered", "niece"))

    def test_a_refusal_for_another_reason_stays(self):
        _, one = self.lesson()
        out = self.receive(self.brain("ben"), one.replace("niece", "aunt"), ok=False, digits=digits(one.encode()))
        self.assertEqual(out["reason"], "changed_file")


if __name__ == "__main__":
    unittest.main()
