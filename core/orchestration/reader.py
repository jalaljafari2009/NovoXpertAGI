# SPDX-License-Identifier: MIT
"""The ReaderPort boundary of design 3.0 (geometry). Standard library only.

A reader proposes a typed reading of one region. This module never constructs a
reading itself. Two providers exist:

* ``FixtureReader`` is an explicit deterministic test double for rehearsals. Every
  result it returns carries ``provider == "fixture"``. It must never be used for
  user inputs, model scores, promotion to a user journal or release evidence.
* ``ErgtReader`` talks to a private, separately licensed ERGT install that the
  owner points to with the ``NOVOX_ERGT_HOME`` environment variable. The install
  is a program that speaks the JSON contract in docs/specifications/reader-port.md.
  No ERGT code, weights or data live in this repository.

``check_response`` is the single validator of a decoded response. The non-learned
AST baseline in adapters/readers/ast_baseline.py uses it under its own provider
label, ``ast-baseline``. It is never selected by ``reader_for`` and never stands in
for ERGT.

A missing, incompatible or failing real reader returns a precise status. There is
no fallback from the real provider to the fixture.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

REQUEST = "novoxpert.reader.request/1"
RESPONSE = "novoxpert.reader.response/1"
ENV = "NOVOX_ERGT_HOME"
ENTRY = "ergt_reader.py"
STATUSES = frozenset({"proposed", "unavailable", "unsupported_task", "incompatible",
                      "invalid_request"})
MAX_TEXT = 64 * 1024
MAX_RESPONSE = 1024 * 1024
TIMEOUT = 30


@dataclass(frozen=True)
class Binding:
    """One directed, typed relation between two mentions, with its source span."""
    head: str
    tail: str
    relation: str
    span: tuple[int, int]
    score: float | None = None


@dataclass(frozen=True)
class Reading:
    """A proposal. Admission into the world model is a separate decision."""
    source: str
    bindings: tuple[Binding, ...]
    alternatives: tuple[tuple[Binding, ...], ...] = ()
    unresolved: tuple[str, ...] = ()

    @property
    def ambiguous(self):
        return bool(self.alternatives) or bool(self.unresolved)


@dataclass(frozen=True)
class Region:
    source: str
    text: str
    task: str

    def __post_init__(self):
        for label in ("source", "task"):
            value = getattr(self, label)
            if not isinstance(value, str) or not value.strip() or len(value) > 200:
                raise ValueError("Invalid " + label)
        if not isinstance(self.text, str) or len(self.text) > MAX_TEXT or "\0" in self.text:
            raise ValueError("Invalid region text")

    @property
    def digest(self):
        return sha256(json.dumps([self.task, self.source, self.text]).encode()).hexdigest()


@dataclass(frozen=True)
class ReadResult:
    provider: str  # "fixture", "ergt", "ast-baseline" or "unavailable"
    status: str
    reason: str
    reader: str | None = None  # family/version as reported, or None
    fingerprint: str | None = None
    reading: Reading | None = None

    @property
    def usable(self):
        return self.status == "proposed" and self.reading is not None


def _unavailable(reason, status="unavailable", reader=None, fingerprint=None):
    return ReadResult("unavailable", status, reason, reader, fingerprint)


def _binding(raw):
    if type(raw) is not dict or set(raw) - {"head", "tail", "relation", "span", "score"}:
        raise ValueError
    span = raw["span"]
    if (not all(isinstance(raw[k], str) and raw[k] for k in ("head", "tail", "relation"))
            or type(span) is not list or len(span) != 2
            or not all(type(x) is int and x >= 0 for x in span) or span[0] > span[1]):
        raise ValueError
    score = raw.get("score")
    if score is not None and (type(score) not in (int, float) or not 0 <= score <= 1):
        raise ValueError
    return Binding(raw["head"], raw["tail"], raw["relation"], (span[0], span[1]),
                   None if score is None else float(score))


def parse_reading(raw, region: Region) -> Reading:
    """Validate an untrusted reading. Unknown fields or out-of-range spans are refused."""
    if type(raw) is not dict or set(raw) != {"source", "bindings", "alternatives", "unresolved"}:
        raise ValueError
    if raw["source"] != region.source:
        raise ValueError
    if any(type(raw[k]) not in (list, tuple) for k in ("bindings", "alternatives", "unresolved")):
        raise ValueError
    bindings = tuple(_binding(b) for b in raw["bindings"])
    alternatives = tuple(tuple(_binding(b) for b in alt) for alt in raw["alternatives"])
    unresolved = tuple(raw["unresolved"])
    if not all(isinstance(u, str) and u for u in unresolved):
        raise ValueError
    for b in bindings + tuple(x for alt in alternatives for x in alt):
        if b.span[1] > len(region.text):
            raise ValueError
    return Reading(region.source, bindings, alternatives, unresolved)


class FixtureReader:
    """Deterministic test double. Its readings are supplied by the test author."""

    provider = "fixture"
    version = "fixture/1"

    def __init__(self, readings):
        # readings: region digest -> Reading. Anything else is unsupported.
        self._readings = dict(readings)

    def read(self, region: Region, accept=None) -> ReadResult:
        if accept is not None and self.version not in accept:
            return _unavailable("reader_version", "incompatible", self.version)
        reading = self._readings.get(region.digest)
        if reading is None:
            return ReadResult("fixture", "unsupported_task", "no_fixture_for_region",
                              self.version)
        return ReadResult("fixture", "proposed", "fixture", self.version, None, reading)


class ErgtReader:
    """Locate a private ERGT install via NOVOX_ERGT_HOME and ask it for a reading."""

    provider = "ergt"

    def __init__(self, home=None, *, environ=None, python=None, timeout=TIMEOUT):
        environ = os.environ if environ is None else environ
        self._home = home if home is not None else environ.get(ENV)
        self._python = python or sys.executable
        self._timeout = timeout

    def locate(self):
        """Return (entry path, None) or (None, reason) without running anything."""
        if not self._home:
            return None, "not_configured"
        home = Path(self._home)
        if not home.is_absolute():
            return None, "home_not_absolute"
        entry = home / ENTRY
        if not home.is_dir() or not entry.is_file() or entry.is_symlink():
            return None, "not_installed"
        return entry, None

    def read(self, region: Region, accept=None) -> ReadResult:
        entry, problem = self.locate()
        if problem:
            return _unavailable(problem)
        request = {"schema": REQUEST, "task": region.task,
                   "region": {"source": region.source, "text": region.text,
                              "start": 0, "end": len(region.text)},
                   "context": {}, "accept_readers": None if accept is None else list(accept)}
        env = {k: v for k, v in os.environ.items()
               if k.upper() in {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH", "LANG"}}
        try:
            proc = subprocess.run([self._python, "-I", "-B", str(entry)],
                                  input=json.dumps(request).encode("utf-8"),
                                  capture_output=True, timeout=self._timeout,
                                  cwd=str(entry.parent), env=env)
        except subprocess.TimeoutExpired:
            return _unavailable("timeout")
        except OSError:
            return _unavailable("launch_failed")
        if proc.returncode != 0 or len(proc.stdout) > MAX_RESPONSE:
            return _unavailable("reader_failed")
        return self._interpret(proc.stdout, region, accept)

    def _interpret(self, raw, region, accept):
        try:
            answer = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError):
            return _unavailable("malformed_response")
        return check_response(answer, region, accept, self.provider)


def check_response(answer, region: Region, accept=None, provider="ergt") -> ReadResult:
    """Validate one decoded novoxpert.reader.response/1 against its request region.

    A valid reading is labelled with ``provider``. Anything else is unavailable."""
    if type(answer) is not dict or answer.get("schema") != RESPONSE:
        return _unavailable("response_schema", "incompatible")
    status, reason, reader = answer.get("status"), answer.get("reason"), answer.get("reader")
    if (not isinstance(status, str) or status not in STATUSES or not isinstance(reason, str)
            or (reader is not None and (type(reader) is not dict
                                        or not isinstance(reader.get("version"), str)))):
        return _unavailable("malformed_response")
    version = reader and reader["version"]
    fingerprint = reader and reader.get("fingerprint")
    if status != "proposed":
        return _unavailable(reason, status, version, fingerprint)
    if accept is not None and version not in accept:
        return _unavailable("reader_version", "incompatible", version, fingerprint)
    try:
        reading = parse_reading(answer.get("reading"), region)
    except (ValueError, KeyError, TypeError):
        return _unavailable("malformed_reading", "unavailable", version, fingerprint)
    return ReadResult(provider, "proposed", reason, version, fingerprint, reading)


def reader_for(mode, *, fixture=None, environ=None):
    """Select a provider by explicit mode. "real" never returns a fixture."""
    if mode == "fixture":
        if not isinstance(fixture, FixtureReader):
            raise ValueError("Fixture mode needs an explicit FixtureReader")
        return fixture
    if mode == "real":
        return ErgtReader(environ=environ)
    raise ValueError("Unknown reader mode")
