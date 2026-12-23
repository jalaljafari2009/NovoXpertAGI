# SPDX-License-Identifier: MIT
"""G3: the ReaderPort boundary. Contract stubs stand in for a private install.

The stubs below are written into temporary folders by this test. They are not ERGT
and report the identity "contract-stub". They exercise only the adapter's parsing,
version and failure handling.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from core.orchestration.reader import (ENV, ENTRY, Binding, ErgtReader, FixtureReader,
                                       check_response,
                                       Reading, Region, reader_for)
from core.orchestration.rehearsal import Message, fixture_for

REGION = Region("receipts", "receipt r27 from shop-a\n", "shop_receipts")
STUB = "import sys\nsys.stdin.read()\nsys.stdout.write(%r)\n"


def reading(**extra):
    base = {"source": "receipts", "alternatives": [], "unresolved": [],
            "bindings": [{"head": "msg:0", "tail": "shop-a", "relation": "issued_by",
                          "span": [11, 23], "score": 0.9}]}
    base.update(extra)
    return base


def answer(status="proposed", version="contract-stub/1", body=None, **extra):
    value = {"schema": "novoxpert.reader.response/1", "status": status, "reason": "stub",
             "reader": {"version": version, "fingerprint": "sha256:" + "0" * 64},
             "reading": body if body is not None else (reading() if status == "proposed" else None)}
    value.update(extra)
    return value


class ReaderPort(unittest.TestCase):
    def install(self, folder, response, code=None):
        text = code if code is not None else STUB % json.dumps(response)
        (Path(folder) / ENTRY).write_text(text, encoding="utf-8")
        return ErgtReader(environ={ENV: folder})

    def test_missing_reader_is_precise_and_never_a_fixture(self):
        for environ, reason in (({}, "not_configured"), ({ENV: "relative/path"}, "home_not_absolute")):
            result = ErgtReader(environ=environ).read(REGION)
            self.assertEqual((result.provider, result.status, result.reason),
                             ("unavailable", "unavailable", reason))
            self.assertFalse(result.usable)
        with TemporaryDirectory() as empty:
            result = ErgtReader(environ={ENV: empty}).read(REGION)
            self.assertEqual(result.reason, "not_installed")
        self.assertIsInstance(reader_for("real", environ={}), ErgtReader)
        with self.assertRaises(ValueError):
            reader_for("fixture")  # A fixture must be supplied explicitly, never implied.

    def test_fixture_is_labelled_at_the_boundary(self):
        region, fixture = fixture_for((Message("shop-a", 27, 100),))
        result = fixture.read(region)
        self.assertEqual((result.provider, result.status, result.reader),
                         ("fixture", "proposed", "fixture/1"))
        unknown = fixture.read(REGION)
        self.assertEqual((unknown.provider, unknown.status), ("fixture", "unsupported_task"))
        self.assertEqual(fixture.read(region, accept=["ergt-nt3/example"]).status,
                         "incompatible")

    def test_stub_reading_passes_through_with_its_identity(self):
        with TemporaryDirectory() as home:
            result = self.install(home, answer()).read(REGION)
            self.assertEqual((result.provider, result.status, result.reader),
                             ("ergt", "proposed", "contract-stub/1"))
            self.assertEqual(result.reading.bindings[0],
                             Binding("msg:0", "shop-a", "issued_by", (11, 23), 0.9))

    def test_version_rejection(self):
        with TemporaryDirectory() as home:
            reader = self.install(home, answer())
            result = reader.read(REGION, accept=["ergt-nt3/example"])
            self.assertEqual((result.provider, result.status, result.reason),
                             ("unavailable", "incompatible", "reader_version"))
            reader = self.install(home, answer(schema="novoxpert.reader.response/2"))
            self.assertEqual(reader.read(REGION).status, "incompatible")

    def test_ambiguous_binding_is_kept_as_alternative(self):
        rival = [{"head": "msg:0", "tail": "relay-x", "relation": "issued_by", "span": [11, 23]}]
        with TemporaryDirectory() as home:
            result = self.install(home, answer(body=reading(
                alternatives=[rival], unresolved=["issuer:msg:0"]))).read(REGION)
            self.assertTrue(result.usable)
            self.assertTrue(result.reading.ambiguous)
            self.assertEqual(result.reading.alternatives[0][0].tail, "relay-x")

    def test_malformed_or_unsupported_answers_are_refused(self):
        bad = [reading(extra=1), reading(source="other"),
               reading(bindings=[{"head": "a", "tail": "b", "relation": "r", "span": [0, 999]}]),
               reading(bindings=[{"head": "a", "tail": "b", "relation": "r", "span": [3, 1]}]),
               reading(bindings=[{"head": "a", "tail": "b", "relation": "r", "span": [0, 1],
                                  "score": 7}])]
        with TemporaryDirectory() as home:
            for body in bad:
                with self.subTest(body=body):
                    result = self.install(home, answer(body=body)).read(REGION)
                    self.assertEqual((result.provider, result.reason),
                                     ("unavailable", "malformed_reading"))
            result = self.install(home, answer("unsupported_task")).read(REGION)
            self.assertEqual((result.provider, result.status), ("unavailable", "unsupported_task"))
            failing = self.install(home, None, code="raise SystemExit(3)\n").read(REGION)
            self.assertEqual(failing.reason, "reader_failed")
            garbage = self.install(home, None, code="print('not json')\n").read(REGION)
            self.assertEqual(garbage.reason, "malformed_response")

    def test_wrong_json_types_are_refused_without_raising(self):
        region = Region("s", "text", "t")
        reading = {"source": "s", "bindings": [], "alternatives": [], "unresolved": []}
        answer = {"schema": "novoxpert.reader.response/1", "status": "proposed", "reason": "r",
                  "reader": {"version": "stub/1"}, "reading": reading}
        self.assertTrue(check_response(answer, region).usable)
        for status in ([], {}, None, 1):
            result = check_response(dict(answer, status=status), region)
            self.assertEqual((result.status, result.reason),
                             ("unavailable", "malformed_response"))
        for delta in ({"bindings": {}}, {"alternatives": ""}, {"unresolved": "abc"}):
            result = check_response(dict(answer, reading=dict(reading, **delta)), region)
            self.assertEqual(result.reason, "malformed_reading", delta)

    def test_timeout_is_reported(self):
        with TemporaryDirectory() as home:
            (Path(home) / ENTRY).write_text("import time\ntime.sleep(5)\n", encoding="utf-8")
            result = ErgtReader(environ={ENV: home}, timeout=0.5).read(REGION)
            self.assertEqual((result.provider, result.reason), ("unavailable", "timeout"))

    def test_region_limits(self):
        with self.assertRaises(ValueError):
            Region("s", "x\0", "t")
        with self.assertRaises(ValueError):
            Region("", "x", "t")
        self.assertFalse(Reading("s", ()).ambiguous)


if __name__ == "__main__":
    unittest.main()
