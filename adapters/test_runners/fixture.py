# SPDX-License-Identifier: MIT
"""A separately authored behavioral check for a deduplication rule (M3).

The check replays the invented deliveries of core/world-model/trial.py, which it
reads without changing. A rule is data: the visible fields that identify a repeat
delivery. A fixed interpreter applies it. No project code is executed. The
evaluator knows each delivery's logical intention. The rule never sees it.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VISIBLE = ("delivery_key", "item")
STATUSES = ("pass", "fail", "skipped", "interrupted", "unknown")


def load_trial():
    spec = spec_from_file_location("novo_trial_fixture", ROOT / "core/world-model/trial.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TRIAL = load_trial()
CASES = {case.name: case for case in TRIAL.CASES}


@dataclass(frozen=True)
class Observation:
    """A local test observation. Source text and raw logs stay out."""
    status: str
    executed: int
    failed: int
    skipped: int
    failures: tuple[str, ...] = ()

    def __post_init__(self):
        if self.status not in STATUSES:
            raise ValueError("Unknown test status")


def to_observation(exit_status, executed=None, failed=None, skipped=None, failures=()):
    """Interpret a finished run. A bare zero exit status proves nothing."""
    if exit_status is None:
        return Observation("interrupted", executed or 0, failed or 0, skipped or 0)
    if executed is None or failed is None or skipped is None:
        return Observation("unknown", 0, 0, 0)
    if failed or exit_status != 0:
        return Observation("fail", executed, failed, skipped, tuple(failures))
    if executed == 0:
        return Observation("skipped", 0, 0, skipped)
    return Observation("pass", executed, 0, skipped)


def check_fields(fields):
    fields = tuple(fields)
    if not fields or len(set(fields)) != len(fields) or not set(fields) <= set(VISIBLE):
        raise ValueError("A rule compares one or more distinct visible fields")
    return fields


def apply_rule(fields, sends):
    """Keep a delivery unless an earlier one matched on every listed field."""
    seen, kept = set(), Counter()
    for event in sends:
        key = tuple(getattr(event, field) for field in check_fields(fields))
        if key not in seen:
            seen.add(key)
            kept[event.item] += 1
    return kept


def expected(case):
    intentions = {}
    for event in case.sends:
        intentions.setdefault(event.logical_id, event.item)
    return Counter(intentions.values())


def indistinguishable(required):
    """Pairs of required cases with identical visible input and different expectations."""
    pairs = []
    names = sorted(required)
    for i, left in enumerate(names):
        for right in names[i + 1:]:
            a, b = CASES[left], CASES[right]
            visible = [tuple((e.delivery_key, e.item) for e in c.sends) for c in (a, b)]
            if visible[0] == visible[1] and expected(a) != expected(b):
                pairs.append((left, right))
    return tuple(pairs)


def run_check(fields, required):
    """Run every required case. Cases outside the request are reported as skipped."""
    unknown = set(required) - set(CASES)
    if unknown:
        raise ValueError(f"Unknown cases {sorted(unknown)}")
    failures = tuple(name for name in sorted(required)
                     if apply_rule(fields, CASES[name].sends) != expected(CASES[name]))
    return to_observation(0, len(required), len(failures),
                          len(CASES) - len(set(required)), failures)
