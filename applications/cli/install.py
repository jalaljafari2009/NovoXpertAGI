# SPDX-License-Identifier: MIT
"""Install a starting package of rules into a world journal, offline.

  python -B applications/cli/v3.py install --world W --package family-rules-1 --by NAME [--also usual]

Every rule goes in through ``teach``. The teacher is the package and not the person who
installs it, so ``origins`` shows where a rule comes from and one package never counts as two
teachers. The person is kept in the note. Each group of a package is one reference, so
``withdraw --reference`` takes a whole group back and ``withdraw --rule`` one rule.

The package never argues with what is stored: a pair with another result and a rule under
doubt are left alone and listed. The group "never" holds rules that only look true. It is
documentation and cannot be installed.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
import re

from adapters.readers.origins import held, open_reference, reference_root, revoked
from adapters.readers.teachings import teachings

DATA = Path(__file__).with_name("data")
DEFAULT, OPTIONAL = "always", ("usual",)
REMARK = ("The group 'usual' is true in ordinary families and gives wrong answers in some real ones, "
          "for example with half-siblings.")


def packages():
    return sorted(p.stem for p in DATA.glob("*.json"))


def load(name):
    """One package by name. Only files that come with the program can be named."""
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or name not in packages():
        raise ValueError("Unknown package. Available: " + ", ".join(packages()))
    package = json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))
    if package["package"] != name:
        raise ValueError("The package file has another name inside")
    return package


def reference(package, group):
    return f"{package['package']}: {group}"


@contextmanager
def _reading_once(world):
    """Read the journal again only after a write. One ``teach`` reads the same view many times.

    Every write raises the generation, also a write of another process. The views are only read.
    """
    known = {}

    def once(read):
        def cached(owner, scope=None):
            now, what = world.generation, (read.__name__, owner, scope)
            if known.get(what, (None,))[0] != now:
                known[what] = now, read(owner, scope)
            return known[what][1]
        return cached
    world.project, world.evidence = once(world.project), once(world.evidence)
    try:
        yield
    finally:
        del world.project, world.evidence


def install(world, owner, scope, request, schema, teach, views):
    """``teach`` and ``views`` are those of the command line, so every rule meets the same checks."""
    with _reading_once(world):
        return _install(world, owner, scope, request, schema, teach, views)


def _install(world, owner, scope, request, schema, teach, views):
    package, by = load(request["package"]), request["by"]
    name, groups = package["package"], [DEFAULT, *([request["also"]] if request.get("also") else [])]
    dead = revoked(world, owner, scope)
    gone = [g for g in groups if reference_root(reference(package, g)) in dead]
    if gone:
        return {"ok": False, "status": "refused", "reason": "package_withdrawn", "package": name, "groups": gone,
                "hint": "This version was withdrawn in this scope, and that is final. Nothing was installed. "
                        "Install a newer version of the package, or use another scope."}
    if dead:                                                # Only a withdrawal can put an origin on hold.
        for g in groups:
            open_reference(world, owner, scope, reference(package, g))
        waiting = [g for g in groups if reference_root(reference(package, g)) in held(world, owner, scope)]
        if waiting:
            return {"ok": False, "status": "refused", "reason": "package_on_hold", "package": name, "groups": waiting,
                    "hint": "A withdrawn source has the same content. No rule was installed. If the package is "
                            "independent of it, use release --reference and install again."}
    note = f"Installed by {by}." + (f" {request['note']}" if request.get("note") else "")
    installed, already, skipped = [], [], []
    for entry in package["rules"]:
        rule = entry["rule"]
        if entry["group"] not in groups:
            continue
        mine = any(t["rule"] == rule and t["by"] == name for t in teachings(world, owner, scope, schema, rule[:2]))
        stored = views(world, scope, rule[:2])
        if not mine:
            # As in ``teach``: what only came in a file, and says so in its hint, stands in nobody's way.
            others = [stored[r]["rule"] for r in sorted(stored) if r != rule[2] and "hint" not in stored[r]]
            if others:
                skipped.append({"rule": rule, "reason": "another_rule_is_stored", "stored": others})
                continue
            if stored.get(rule[2], {}).get("held"):         # A second origin could lift the doubt.
                skipped.append({"rule": rule, "reason": "under_doubt"})
                continue
        done = teach(world, scope, {"rule": rule, "by": name, "reference": reference(package, entry["group"]),
                                    "note": note})          # Also finishes a rule that was interrupted.
        if not done["ok"]:
            skipped.append({"rule": rule, "reason": done["reason"]})
        else:
            (already if done["status"] == "already_taught" else installed).append(rule)
    doubted = [rule for rule in installed + already if views(world, scope, rule[:2])[rule[2]].get("held")]
    return {"ok": True, "status": "installed" if installed else "already_installed", "package": name,
            "installed_by": by, "groups": {g: reference(package, g) for g in groups}, "installed": len(installed),
            "already_installed": len(already), "skipped": skipped, "under_doubt": sorted(doubted), "remark": REMARK}
