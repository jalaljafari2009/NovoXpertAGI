# SPDX-License-Identifier: MIT
"""Design 3.0 from the command line: an invented rehearsal, and a request to a real reader.

  python -B applications/cli/v3.py status
  python -B applications/cli/v3.py check --initial 1000 --order shop-a:27:100 --order shop-a:27:100
  python -B applications/cli/v3.py check ... --execute --implementation none
  python -B applications/cli/v3.py check ... --reader real      (needs NOVOX_ERGT_HOME)
  python -B applications/cli/v3.py handoff ...

The editor worker calls handle() with the same request, so both routes share one
service. "fixture" mode is a rehearsal and says so in every result.

"read" is not a rehearsal. It takes the owner's own text and uses the local ERGT reader or
nothing: there is no fixture and no parser on this path, and no option that selects one.

  python -B applications/cli/v3.py read kinship_text --text-file story.txt \\
      --gender Ava=female --gender Ben=male --question Ava Ben --world /private/world.sqlite3
  python -B applications/cli/v3.py read a3_problem_text --text-file problem.txt

It exits 0 for a stored, usable reading, 1 for any other outcome and 2 for a malformed
command. The reason is always in the output. It needs NOVOX_ERGT_HOME, and
NOVOX_ERGT_PYTHON when the reader needs another interpreter.

Eleven commands work on the relations that "read" stored. They start no reader:

  v3.py confirm  --world W --source S --relation Ava brother Ben --by NAME
  v3.py teach    --world W --rule brother daughter niece --story S --by NAME
  v3.py ask      --world W --question Ava Cleo [--source S]
  v3.py challenge --world W --rule brother daughter niece --story S --by NAME
  v3.py draft    --world W --question Ava Cleo [--source S]
  v3.py install  --world W --package family-rules-1 --by NAME [--also usual]
  v3.py pursue   --world W --question Ava Cleo --budget 2 [--source S]
  v3.py withdraw --world W --rule brother daughter [--from SENDER] --by NAME
  v3.py release  --world W --story S --by NAME --note WHY
  v3.py share    --world W --rule brother daughter niece --as NAME [--withdraw] [--out FILE]
  v3.py receive  --world W --file FILE --from NAME [--accept]

Nothing is confirmed or taught unless a person runs the command. The name given with --by
is recorded, not verified. A rule is provisional until a second person teaches the same result
from an independent origin. A challenge puts it under doubt and deletes nothing.
A copy of a withdrawn story is on hold until a person releases it. When nothing else is missing for
an answer, ``ask`` says which source a person could release after a check. They exit 0 when done, 1 when refused and 2 when malformed.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
from itertools import combinations
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.orchestration import learning, service
from core.orchestration.reader import ENV, ENV_PYTHON, ErgtReader, ReadResult, Region
from core.orchestration.rehearsal import IMPLEMENTATIONS, Message, Shop, fixture_for
from core.orchestration.shape import WrongShape, misshapen, records as records_of
from core.orchestration.world import Key, World, WorldError, digest

MAX_ORDERS = 8
OWNER = "cli-owner"
# Task -> reader family. A program that names itself anything else is refused, so a parser or
# a stub placed in the reader's folder cannot pass as the learned reader under its own name.
READ_TASKS = {"kinship_text": "ergt-nt3", "a3_problem_text": "ergt-a3"}
READ_CONTEXT = {"kinship_text": {"genders", "question"}, "a3_problem_text": set()}
READ_FIELDS = {"v", "op", "task", "text", "source", "scope", "context", "world", "timeout"}
READ_TIMEOUT, MAX_READ_TIMEOUT = 180, 3600   # Seconds. A learned reader loads its model per request.
FINGERPRINT = re.compile(r"sha256:[a-f0-9]{64}")
GRAPH_SCOPE = "kinship_text"                 # The scope that "read kinship_text" stores under.
TAUGHT = "novoxpert.taught-rule/1"
_GRAPH = {"v", "op", "world", "scope"}
_TARGET = {"by", "note", "relation", "source", "record"}
GRAPH_FIELDS = {"confirm": _GRAPH | _TARGET, "withdraw": _GRAPH | _TARGET | {"rule", "from", "story", "reference", "challenge"},
                "teach": _GRAPH | {"by", "note", "rule", "story", "reference"},
                "challenge": _GRAPH | {"by", "note", "rule", "story", "reference"},
                "release": _GRAPH | {"by", "note", "story", "reference", "origin"},
                "share": _GRAPH | {"as", "rule", "withdraw", "out"}, "receive": _GRAPH | {"from", "file", "accept"},
                "ask": _GRAPH | {"question", "source"}, "draft": _GRAPH | {"question", "source"},
                "pursue": _GRAPH | {"question", "source", "budget"},
                "install": _GRAPH | {"by", "note", "package", "also"}}
QUESTIONS = ("ask", "draft", "pursue")       # They confirm and teach nothing, so they take no name.
NAMED = {"share": "as", "receive": "from"}   # Who sends a file. Every other command says "by".
MAX_TRIALS = 8                               # ``ask`` tries out a release on at most this many sources.


def _orders(raw):
    if type(raw) is not list or not 1 <= len(raw) <= MAX_ORDERS:
        raise ValueError("One to eight orders")
    out = []
    for item in raw:
        if type(item) is not list or len(item) != 4:
            raise ValueError("An order is [issuer or null, number, amount, endpoint]")
        issuer, number, amount, endpoint = item
        if issuer is not None and (not isinstance(issuer, str) or not issuer.strip()):
            raise ValueError("Invalid issuer")
        if type(number) is not int or type(amount) is not int or amount <= 0 or number < 0:
            raise ValueError("Integer order number and positive amount")
        if not isinstance(endpoint, str) or not endpoint.strip():
            raise ValueError("Invalid endpoint")
        out.append(Message(issuer, number, amount, endpoint))
    return tuple(out)


def status(environ=None):
    environ = os.environ if environ is None else environ
    entry, problem = ErgtReader(environ=environ).locate()
    if entry:
        note = ("An ERGT reader is configured. It was located, not run. Each reading reports "
                "its version and profile.")
    else:
        note = f"No ERGT reader is installed ({problem}). The read operation will refuse. Nothing replaces it."
    return {"version": service.VERSION, "modes": ["legacy", "rehearsal", "real"],
            "default_mode": "legacy", "offline": True, "external_calls": 0,
            "teacher_budget": learning.DEFAULT_TEACHER_BUDGET,
            "real_reader": "located" if entry else problem, "real_reader_env": ENV,
            "configured_reader": {
                "provider": "ergt" if entry else "none", "installed": bool(entry), "reason": problem,
                "interpreter": ENV_PYTHON if environ.get(ENV_PYTHON) else "this interpreter",
                "tasks": sorted(READ_TASKS), "verified": False, "note": note},
            "pending_judgments": []}


def _context(task, raw):
    raw = {} if raw is None else raw
    if type(raw) is not dict or not set(raw) <= READ_CONTEXT[task]:
        raise ValueError("Unknown context for this task")
    genders, ask = raw.get("genders"), raw.get("question")
    if genders is not None and (type(genders) is not dict or not all(
            isinstance(x, str) and x.strip() for pair in genders.items() for x in pair)):
        raise ValueError("Genders map each name to one word")
    if ask is not None and (type(ask) is not list or len(ask) != 2 or not all(
            isinstance(x, str) and x.strip() for x in ask) or ask[0] == ask[1]):
        raise ValueError("A question names two different people")
    return dict(raw)


def _profile_view(result):
    """The profile as reported, and one line that says what it amounts to."""
    p = result.profile
    if p is None:
        if result.reason == "malformed_profile":
            return "not reported", "The reader sent a malformed profile record. The reading was refused."
        return "not reported", ("The reader did not say how it ran." if result.usable else
                                "There is no reading to describe.")
    if p["fallback"]:
        cause = p["error_type"] or p["reason"]
        return p, f"Fallback: {p['requested']} was requested, {p['used']} was used ({cause})."
    if p["used"] != p["requested"]:
        return p, f"{p['requested']} was requested, {p['used']} was used ({p['reason']})."
    return p, f"{p['used']} was requested and used."


def _composed(edges, world, scope, ask, basis, notice=True):
    from core.orchestration.composition import held_rules, received_only, rules, search_limit, settled_answer
    table, held, received = (find(world, OWNER, scope) for find in (rules, held_rules, received_only))
    a = settled_answer(edges, table, *ask, held, received)
    out = {"basis": basis, "status": a.status, "relation": a.relation, "used": list(a.used),
           "missing": [list(pair) for pair in a.missing]}
    if received and a.status == "answered" and settled_answer(edges, table, *ask, held).status == "conflict":
        out["received_disagrees"] = True      # A rule from a file leads elsewhere, over another path.
    if notice:
        out.update(search_limit(edges, *ask))
    return dict(out, held=[list(rule) for rule in a.held]) if a.held else out


def _answers(world, scope, stored, ask):
    """Two answers that must not be confused.

    ``answer`` depends on supported records only. ``proposal`` also uses the relations that
    this reading proposed and nobody has confirmed, so it is shown and never relied on.
    """
    from adapters.readers.world_bridge import relations
    mine = {k.text for k in stored.keys}
    contested = {r["key"] for r in records_of(world, OWNER, scope) if r["payload"].get("contested")}
    proposed = [e for e in relations(world, OWNER, scope, supported_only=False)
                if e[3] in mine and e[3] not in contested]
    return {"answer": _composed(relations(world, OWNER, scope), world, scope, ask, "supported records"),
            "proposal": _composed(proposed, world, scope, ask, "unconfirmed relations of this reading")}


def _unreadable(world, scope):
    """Name what no command reads, so that the owner can withdraw it. ``withdraw --record`` does that."""
    with world.near(OWNER, scope, lambda near: None):         # Every slice holds them.
        found = misshapen(world, OWNER, scope)
    return {"unreadable": found} if found else {}


def _open_world(path):
    try:
        return World(":memory:" if path is None else path)
    except (WorldError, sqlite3.Error):
        return None


def read(request, environ=None):
    """One text to the local ERGT reader. It has no other provider and no fallback of its own."""
    # Imported here because the editor package ships the rehearsal without these modules.
    from adapters.readers.origins import same_text
    from adapters.readers.world_bridge import store_reading
    environ = os.environ if environ is None else environ
    if set(request) - READ_FIELDS:
        raise ValueError("Unknown field in a read request")
    task, text = request.get("task"), request.get("text")
    if not isinstance(task, str) or task not in READ_TASKS:
        raise ValueError("Read one of: " + ", ".join(sorted(READ_TASKS)))
    if not isinstance(text, str) or not text.strip():
        raise ValueError("A text is required")
    context = _context(task, request.get("context"))
    timeout = request.get("timeout", READ_TIMEOUT)
    if type(timeout) not in (int, float) or not 0 < timeout <= MAX_READ_TIMEOUT:
        raise ValueError(f"Timeout must be above 0 and at most {MAX_READ_TIMEOUT} seconds")
    # Same text, same source: a repeat is a replay. Another text must not share its records.
    source = request.get("source") or "text-" + Region("text", text, task).digest[:16]
    region = Region(source, text, task)
    scope = request.get("scope") or task
    if not isinstance(scope, str) or not scope.strip() or len(scope) > 200:
        raise ValueError("Invalid scope")
    path = request.get("world")
    out = {"v": 1, "op": "read", "task": task, "source": source, "scope": scope}
    if path is not None:                     # Refuse a bad journal before the slow part.
        if not isinstance(path, str) or not Path(path).is_absolute():
            raise ValueError("The world journal needs an absolute path")
        if Path(path).exists():
            world = _open_world(path)
            usable = world is not None
            if usable:
                world.close()
        else:
            usable = Path(path).parent.is_dir()   # Created only once there is a reading to store.
        if not usable:
            return dict(out, provider="unavailable", reader=None, fingerprint=None,
                        profile="not reported", profile_note="The reader was not started.",
                        status="unavailable", reason="world_unusable", usable=False, ok=False)
    result = ErgtReader(environ=environ, python=environ.get(ENV_PYTHON) or None,
                        timeout=timeout).read(region, context=context)
    if result.usable and (not (result.reader or "").startswith(READ_TASKS[task] + "/")
                          or not isinstance(result.fingerprint, str)
                          or not FINGERPRINT.fullmatch(result.fingerprint)):
        result = ReadResult("unavailable", "incompatible", "reader_identity", result.reader,
                            result.fingerprint if isinstance(result.fingerprint, str) else None,
                            None, result.profile)
    view, note = _profile_view(result)
    out.update(provider=result.provider, reader=result.reader, fingerprint=result.fingerprint,
               profile=view, profile_note=note, status=result.status, reason=result.reason,
               usable=result.usable, ok=False)
    if not result.usable:
        return out
    out["reading"] = {
        "bindings": [{"head": b.head, "relation": b.relation, "tail": b.tail, "span": list(b.span),
                      "score": b.score} for b in result.reading.bindings],
        "alternatives": len(result.reading.alternatives), "unresolved": list(result.reading.unresolved)}
    out["decision"] = result.decision
    world = _open_world(path)
    if world is None:
        return dict(out, stored={"status": "failed", "reason": "world_unusable"})
    try:
        with world:
            stored = store_reading(world, OWNER, scope, region, result)
            out["stored"] = {"status": stored.status, "persisted": path is not None, "state": "proposed",
                             **{k: stored.outcomes.count(k)
                                for k in ("imported", "already_seen", "conflict", "withdrawn")}}
            if not out["stored"]["conflict"]:
                out.update(same_text(world, OWNER, scope, source))
            if task == "kinship_text" and context.get("question"):
                out.update(_near_question(
                    world, scope, context["question"], lambda: _answers(world, scope, stored, context["question"]),
                    keys=[k.text for k in stored.keys], told=lambda found: found["answer"])[0])
            out.update(_unreadable(world, scope))
    except WrongShape as exc:
        return dict(out, stored={"status": "failed", "reason": exc.reason, "problem": str(exc)})
    except sqlite3.Error:
        return dict(out, stored={"status": "failed", "reason": "world_unusable"})
    if out["stored"]["conflict"]:
        out["stored"]["reason"] = "conflicting_record"  # Kept in quarantine, never merged.
    out["ok"] = not out["stored"]["conflict"]
    return out


# Operations on the stored graph ------------------------------------------------
def _word(value, label, limit=100):
    if not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > limit:
        raise ValueError("Invalid " + label)
    return value


def _words(value, count, label):
    if type(value) is not list or len(value) != count:
        raise ValueError(f"A {label} has {count} parts")
    return [_word(v, label) for v in value]


def _refused(reason, **more):
    return dict(ok=False, status="refused", reason=reason, **more)


def _relation_view(record):
    p = record["payload"]
    return {"relation": [p["head"], p["relation"], p["tail"]], "source": p["source"],
            "reader": record["origin"], "record": json.loads(record["key"])[3], "state": record["state"]}


def _find_relation(world, scope, request):
    """(record, blocked, None) for exactly one stored relation, or (None, None, refusal)."""
    from adapters.readers.world_bridge import graph
    triple, source, record = request["relation"], request.get("source"), request.get("record")
    rows = [(r, why) for r, why in graph(world, OWNER, scope)
            if [r["payload"][k] for k in ("head", "relation", "tail")] == triple
            and source in (None, r["payload"].get("source"))
            and record in (None, json.loads(r["key"])[3])]
    if len(rows) == 1:
        return (*rows[0], None)
    return None, None, _refused("several_records" if rows else "not_found",
                                candidates=[_relation_view(r) for r, _ in rows])


def _rule_views(world, scope, pair):
    """{result: view} for one pair. The single fields name the first teaching that still counts."""
    from adapters.readers.challenges import rule_views
    return rule_views(world, OWNER, scope, TAUGHT, pair)


def _supplied(world, scope, request):
    """(roots, None) of the story or reference that a person names, or (None, refusal)."""
    from adapters.readers.origins import reference_root, story_roots, story_withdrawn
    from adapters.readers.world_bridge import graph
    story = request.get("story")
    if story is not None and story not in {r["payload"].get("source") for r, _ in graph(world, OWNER, scope)}:
        # A misspelled story would look like a reused rule. The relations of a withdrawn one are gone too.
        return None, _refused("source_withdrawn" if story_withdrawn(world, OWNER, scope, story) else "unknown_story")
    roots = story_roots(world, OWNER, scope, story) if story is not None else {reference_root(request["reference"])}
    reason = _out_of_use(world, scope, roots)
    return (None, _refused(reason)) if reason else (roots, None)


def _out_of_use(world, scope, roots):
    """Why nothing new may rest on these origins, or None."""
    from adapters.readers.origins import bind_origins, held, revoked
    gone = revoked(world, OWNER, scope)
    if not gone or roots & gone:
        return "source_withdrawn" if roots & gone else None
    bind_origins(world, OWNER, scope, TAUGHT)     # An origin has to be opened before it can be on hold.
    return "source_on_hold" if roots & held(world, OWNER, scope) else None


def _confirm(world, scope, request):
    from adapters.readers.origins import bind_origins, root_of, story_withdrawn
    by, source = request["by"], request.get("source")
    record, blocked, refusal = _find_relation(world, scope, request)
    if refusal:
        gone = refusal["reason"] == "not_found" and source and story_withdrawn(world, OWNER, scope, source)
        return _refused("source_withdrawn") if gone else refusal
    reason = _out_of_use(world, scope, {root_of(world, record)})
    if reason:
        return _refused(reason, target=_relation_view(record))
    if blocked:                    # A confirmation cannot settle a rival reading or replace admission.
        return _refused(blocked, target=_relation_view(record))
    target = Key(*json.loads(record["key"]))
    seen = Key(OWNER, "confirmation:" + by, "novoxpert.check/1", digest(target.text)[:32], 1)
    state = "already_confirmed"
    if not world.latest(OWNER, seen.store, seen.store + "/" + seen.record):
        world.admit(seen, "observation", scope,
                    {"confirmed": target.text, "confirmed_by": by, "note": request.get("note")},
                    {"provider": "person", "verifier": by}, "supported")
        state = "confirmed"
    if record["state"] != "supported":
        world.promote(target, seen)
    bind_origins(world, OWNER, scope, TAUGHT)     # Also completes a command that was interrupted here.
    return {"ok": True, "status": state, "confirmed_by": by,
            "target": dict(_relation_view(record), state="supported")}


def _teach(world, scope, request):
    from adapters.readers.challenges import challenges, view as against
    from adapters.readers.origins import bind_origins, same_text
    from adapters.readers.teachings import add, dependent, settle, teachings
    by, story, rule = request["by"], request.get("story"), request["rule"]
    pair, result = rule[:2], rule[2]
    roots, refusal = _supplied(world, scope, request)
    if refusal:
        return refusal
    bind_origins(world, OWNER, scope, TAUGHT)
    # What came in a file never stands in the way of a teaching here.
    known, this = [t for t in teachings(world, OWNER, scope, TAUGHT, pair) if not t["received"]], {"by": by, "roots": roots}
    # Another result is stored beside the first one only when it comes from someone and somewhere else.
    for other, view in _rule_views(world, scope, pair).items():
        rivals = [t for t in known if t["rule"][2] == other]
        if other != result and "hint" not in view and (not rivals or any(dependent(this, t) for t in rivals)):
            return _refused("another_rule_is_stored", stored=view)
    repeated = any(t["rule"] == rule and t["by"] == by and set(t["roots"]) == roots for t in known)
    doubts = [c for c in challenges(world, OWNER, scope, rule) if dependent(this, c)]
    if doubts and not repeated:                   # Otherwise a challenger could lift the hold alone.
        return _refused("not_independent", challenged_by=[against(c) for c in doubts],
                        hint="Withdraw the challenge first, or teach from another origin.")
    if not repeated:
        add(world, OWNER, scope, {"schema": TAUGHT, "rule": rule, "taught_by": by, "story": story,
                                  "reference": request.get("reference"), "note": request.get("note")}, roots)
    settle(world, OWNER, scope, TAUGHT, rule)     # Also completes a command that was interrupted here.
    view = _rule_views(world, scope, pair).get(result)
    if view is None:
        return _refused("conflicting_record")
    view = dict(view, **same_text(world, OWNER, scope, story) if story is not None else {})
    if repeated:
        return {"ok": True, "status": "already_taught", **view}
    return {"ok": True, "status": "taught", **view, "taught_by": by, "story": story,
            "reference": request.get("reference")}


def _challenge(world, scope, request):
    from adapters.readers.challenges import add, challenges, settle
    from adapters.readers.origins import bind_origins
    from adapters.readers.teachings import dependent, teachings
    by, rule = request["by"], request["rule"]
    roots, refusal = _supplied(world, scope, request)
    if refusal:
        return refusal
    if rule[2] not in _rule_views(world, scope, rule[:2]):
        return _refused("not_found")
    this = {"by": by, "roots": roots}
    own = [t for t in teachings(world, OWNER, scope, TAUGHT, rule[:2])
           if t["rule"] == rule and not t["received"] and dependent(this, t)]
    if own:
        return _refused("not_independent", taught=[
            {"story": t["story"], "reference": t["reference"], "taught_by": t["by"]} for t in own],
            hint="This person or origin taught the rule. Use withdraw to take the teaching back.")
    repeated = any(c["by"] == by and set(c["roots"]) == roots for c in challenges(world, OWNER, scope, rule))
    if not repeated:
        bind_origins(world, OWNER, scope, TAUGHT)
        add(world, OWNER, scope, rule, roots, by, request.get("story"), request.get("reference"), request.get("note"))
    settle(world, OWNER, scope, rule)             # Also completes a command that was interrupted here.
    view = _rule_views(world, scope, rule[:2])[rule[2]]
    return {"ok": True, "status": "already_challenged" if repeated else "challenged", "rule": rule, "by": by,
            "state": view["state"], "held": view.get("held", False), "origins": view["origins"],
            "challenged_by": view.get("challenged_by", [])}


def _supported(world, scope, source):
    """The records of one scope, and the relations that an answer may rest on."""
    from adapters.readers.world_bridge import relations
    records = {r["key"]: r for r in records_of(world, OWNER, scope)}
    return records, [e for e in relations(world, OWNER, scope)
                     if source in (None, records[e[3]]["payload"].get("source"))]


def _ask(world, scope, request):
    from adapters.readers.world_bridge import graph
    from applications.cli.install import _reading_once
    from core.orchestration import composition
    source = request.get("source")
    records, edges = _supported(world, scope, source)
    out = _composed(edges, world, scope, request["question"], "supported records")
    used = [records[k] for k in out.pop("used")]
    facts, taught = [r for r in used if "head" in r["payload"]], [r for r in used if "compose" in r["payload"]]

    def triple(r):
        return tuple(r["payload"][k] for k in ("head", "relation", "tail"))

    def use(origins):
        """Reused only when nothing the answer rests on also belongs to a story the rule was taught on."""
        if origins and all(o.get("received") for o in origins):
            return "received"
        origins = [o for o in origins if not o.get("received")]
        stories = {o["story"] for o in origins} - {None}
        if not stories:
            return "general_reference" if origins else "unlabelled"
        own = {triple(r) for r, _ in graph(world, OWNER, scope) if r["payload"].get("source") in stories}
        return ("supplied_for_this_story" if any(r["payload"].get("source") in stories or triple(r) in own
                                                 for r in facts) else "reused_from_another_story")
    out["facts"] = [dict(_relation_view(r), confirmed_by=sorted({
        c["payload"].get("confirmed_by") or c["origin"] for c in records.values()
        if c["kind"] == "observation" and c["payload"].get("confirmed") == r["key"]})) for r in facts]
    views = [_rule_views(world, scope, p["compose"])[p["result"]] for p in (r["payload"] for r in taught)]
    out["rules"] = [dict(v, use=use(v["origins"])) for v in views]
    if "held" in out:
        out["held"] = [dict(_rule_views(world, scope, h[:2])[h[2]]) for h in out["held"]]
    with _reading_once(world):                    # Every view of a rule reads the journal about ten times.
        doubts = [(_rule_views(world, scope, rule[:2])[rule[2]], others) for rule, others in composition.doubts_against(
            world, OWNER, scope, edges, *request["question"])]
    if doubts:                                    # The answer does not use them. Without their challenges it is a conflict.
        out["held_disagrees"] = [dict(rule, **({"only_with": [list(other) for other in others]} if others else {}))
                                 for rule, others in doubts]
    waiting = _on_hold(world, scope, request["question"], source, edges, records)
    if waiting:
        out["on_hold"] = [view for view, _ in waiting]
    return dict(out, ok=True, question=request["question"], source=source)


def _ask_and_suggest(world, scope, request):
    """``ask``, and which sources on hold are the only reason for a missing answer.

    The sets of waiting sources are tried by size, the smallest first, each on a copy in memory. The
    journal stays as it is, and a person decides. Two sets that lead to different answers suggest nothing.
    A withdrawn origin is never on hold itself, so it cannot be among the sources that are tried.
    Trying can take long, so the journal is no longer read then, and another process can write.
    """
    from applications.cli.near import about_command, about_question
    from core.orchestration.composition import stored_rules
    question, source = request["question"], request.get("source")
    with world.one_state():
        out = dict(_near_ask(world, scope, request), **_unreadable(world, scope))
        if out["status"] != "missing" or "on_hold" not in out:
            return out
        with world.near(OWNER, scope, about_question(*question, source)):
            records, edges = _supported(world, scope, source)
            gives = {view["origin"]: what for view, what in _on_hold(
                world, scope, question, source, edges, records) if any(helps for _, _, helps in what)}
            waiting, stored = _to_try(gives), stored_rules(world, OWNER, scope)
            if not waiting:
                return out
            with world.near(OWNER, scope, about_command(world, "release", {"origins": waiting})):
                start = world.snapshot()          # What this question and every release here need, or everything.
    with start:
        return _suggest(start, scope, request, out, edges, stored, gives, waiting)


def _suggest(start, scope, request, out, edges, stored, gives, waiting):
    from core.orchestration.composition import leads_to
    question = request["question"]

    def answer(origins):
        with start.copy() as trial:
            _let_count(trial, scope, origins, "trial", "trial")
            _, edges = _supported(trial, scope, request.get("source"))
            found = _composed(edges, trial, scope, question, out["basis"], notice=False)
            return found["relation"] if found["status"] == "answered" else None

    def possible(origins):
        """What these sources could lead to at most, if no rule stood against another one."""
        things, table = set().union(*(gives[o] for o in origins)), {pair: dict(r) for pair, r in stored.items()}
        for kind, (first, second, third), _ in things:
            if kind == "rule":
                table.setdefault((first, second), {})[third] = "waits"
        return leads_to(edges + [(*what, "waits") for kind, what, _ in things if kind == "relation"], table, *question)

    found = {}
    for some in (some for size in range(len(waiting)) for some in combinations(waiting, size + 1)):
        if possible(some) - set(found):           # Otherwise this set cannot lead to another answer.
            relation = answer(some)
            if relation is not None:
                found.setdefault(relation, sorted(some))
        if len(found) > 1:
            break
    hint = []
    if len(found) == 1:
        (needed,) = found.values()
        out["release_after_check"] = needed
        hint = [f"The answer is missing only because of a source on hold: {', '.join(needed)}."
                f"{' All of them are needed.' if len(needed) > 1 else ''} Check first that it is a source of its own and "
                "not a copy. Only then can the owner let it count, with release --origin."]
    if len(gives) > len(waiting):
        hint.append(f"{len(gives)} sources on hold could help, and only {len(waiting)} of them were tried.")
    return dict(out, hint=" ".join(hint)) if hint else out


def _to_try(gives):
    """At most MAX_TRIALS of the sources that could help. One of each kind comes first, so that copies hide nothing."""
    kinds, ranked = {}, []
    for origin, what in gives.items():
        kinds[what] = kinds.get(what, 0) + 1
        ranked.append((kinds[what], origin))
    return [origin for _, origin in sorted(ranked)][:MAX_TRIALS]


def _on_hold(world, scope, question, source, edges, records):
    """Every source on hold that concerns one question, as (view, {(relation or rule, its words, could it close the gap)}).

    It concerns the question with a relation on a path between the two people, or with a teaching
    or a challenge about a pair that comes up on such a path. All rules count here, also those
    that wait or are under doubt. The question may have an answer already. A record that rests on
    another one that was taken back is listed in the same way, but no release makes it count.
    """
    from adapters.readers.origins import holds, revoked, set_aside
    from core.orchestration.composition import CHALLENGE, answer, pairs_met, paths, rules, stored_rules
    views, aside = holds(world, OWNER, scope), set_aside(world, OWNER, scope)
    if not views and not aside:
        return []
    # A teaching or a challenge waits by itself, or with its story. No rule is stored for it as long as it waits.
    waiting = [(r["payload"], r["key"]) for r in records.values() if r["state"] == "on_hold"
               or r["payload"].get("schema") in (TAUGHT, CHALLENGE) and set(views) & set(r["payload"].get("origin_roots", ()))]
    told = edges + [(p["head"], p["relation"], p["tail"], key) for p, key in waiting
                    if {"head", "relation", "tail"} <= set(p) and source in (None, p.get("source"))]
    taught = {key: (*p["compose"], p["result"]) if "compose" in p else tuple(p["rule"])
              for p, key in waiting if "compose" in p or p.get("schema") == TAUGHT}
    table, every = ({pair: dict(results) for pair, results in found(world, OWNER, scope).items()}
                    for found in (rules, stored_rules))
    missing = set(answer(told, table, *question).missing)
    for some in (table, every):
        for key, rule in taught.items():
            some.setdefault(rule[:2], {}).setdefault(rule[2], key)
    used = {taught.get(key) for key in answer(told, table, *question).used}    # Also needed only after another one.
    met = pairs_met(told, every, *question)
    gives = {edge[3]: ("relation", edge[:3], True) for path in paths(told, *question) for edge in path}
    gives |= {key: ("rule", rule, rule[:2] in missing or rule in used) for key, rule in taught.items() if rule[:2] in met}
    gives |= {key: None for p, key in waiting if p.get("schema") == CHALLENGE
              and p["refutes"][2] in every.get(tuple(p["refutes"][:2]), {}) and tuple(p["refutes"][:2]) in met}
    # A rule that stands can have a second support set that waits.
    gives |= {key: None for key, r in records.items() if key not in gives
              and "compose" in r["payload"] and tuple(r["payload"]["compose"]) in met}
    found, gone = {}, revoked(world, OWNER, scope)
    for key, what in gives.items():
        for clause in (*world.bound_to(key), records[key]["payload"].get("origin_roots") or ()):
            if gone.isdisjoint(clause):                   # A support set without its withdrawn part waits for nothing.
                for root in set(views).intersection(clause):
                    found.setdefault(root, set()).update({what} - {None})
    return ([(views[root], frozenset(found[root])) for root in sorted(found)]
            + [(aside[key], frozenset()) for key in sorted(set(aside) & set(gives))])


def _let_count(world, scope, roots, note, by):
    from adapters.readers import challenges, teachings
    for root in roots:
        world.release_root(OWNER, scope, root, note, released_by=by)
    teachings.settle_all(world, OWNER, scope, TAUGHT)
    challenges.settle_all(world, OWNER, scope)


def _release(world, scope, request):
    """Let a source on hold count again. Only the local owner can decide that two origins are really two."""
    from adapters.readers.origins import holds, named_roots, revoked
    from adapters.readers.world_bridge import graph
    by, (kind, name) = request["by"], next((k, request[k]) for k in ("origin", "story", "reference") if k in request)
    known = {o["root"] for o in world.originals(OWNER, scope)}
    roots = known & {name} if kind == "origin" else named_roots(world, OWNER, scope, kind, name)
    views, evidence = holds(world, OWNER, scope), world.evidence(OWNER, scope)
    if roots & set(views):
        _let_count(world, scope, sorted(roots & set(views)), request["note"], by)
        return {"ok": True, "status": "released", "released_by": by, "note": request["note"],
                "target": [views[root] for root in sorted(roots & set(views))]}
    if roots and roots <= revoked(world, OWNER, scope):
        return _refused("source_withdrawn")
    done = [dict(evidence["released"][root], origin=root) for root in sorted(roots & set(evidence["released"]))]
    if done:
        return {"ok": True, "status": "already_released", "target": done}
    read_only = kind == "story" and any(r["payload"].get("source") == name for r, _ in graph(world, OWNER, scope))
    return _refused("not_on_hold" if roots or read_only else "not_found")


def _withdraw(world, scope, request):
    """Withdraw one thing, and say what waits from now on: other sources with the same content, and what was made from it."""
    from adapters.readers.origins import holds, set_aside
    from adapters.readers.sharing import to_take_back
    def on_hold():
        return {**holds(world, OWNER, scope), **set_aside(world, OWNER, scope)}
    before = on_hold()
    out = _take_out(world, scope, request)
    waiting = [view for name, view in on_hold().items() if name not in before]
    shared = to_take_back(world, OWNER, scope, TAUGHT) if out["ok"] else []
    return dict(out, **({"on_hold": waiting} if waiting else {}), **({"takeback_to_send": shared} if shared else {}))


def _take_out(world, scope, request):
    by = request["by"]
    if not {"story", "reference", "rule", "relation", "challenge"} & set(request):      # Only the record is named.
        found = [r for r in misshapen(world, OWNER, scope) if r["record"] == request["record"]
                 and request.get("source") in (None, r["store"])]
        if len(found) != 1:
            return _refused("several_records" if found else "not_found", candidates=found)
        view, = found
        return _take_out_record(world, scope, request, Key(*json.loads(view.pop("key"))), view)
    for kind in ("story", "reference"):
        if request.get(kind) is not None:         # The origin goes, and everything that rests on it.
            from adapters.readers.origins import withdraw_origin
            from adapters.readers import challenges, teachings
            view = withdraw_origin(world, OWNER, scope, kind, request[kind], by, request.get("note"), TAUGHT)
            teachings.settle_all(world, OWNER, scope, TAUGHT)
            challenges.settle_all(world, OWNER, scope)
            return _refused("not_found") if view is None else {
                "ok": True, "status": "withdrawn", "withdrawn_by": by, "target": view}
    if request.get("rule") is not None:
        from adapters.readers.teachings import withdraw_rule
        views, sender = _rule_views(world, scope, request["rule"]), request.get("from")
        stopped = withdraw_rule(world, OWNER, scope, TAUGHT, request["rule"], by, request.get("note"), sender)
        if stopped is None:
            return _refused("not_found")
        if sender is not None:
            left = _rule_views(world, scope, request["rule"])
            return {"ok": True, "status": "withdrawn", "withdrawn_by": by, "target": {
                "from": sender, "rules": [list(r) for r in stopped],
                "rules_stopped": [list(r) for r in stopped if r[2] in views and r[2] not in left]}}
        view = next((v for v in views.values() if v["state"] == "confirmed"), None) or next(
            iter(views.values()), {"rule": list(stopped[0])})
        return {"ok": True, "status": "withdrawn", "withdrawn_by": by,
                "target": dict(view, rules_stopped=[list(r) for r in stopped])}
    if request.get("challenge") is not None:
        from adapters.readers.challenges import challenges, record_view
        found = [c for c in challenges(world, OWNER, scope, request["challenge"])
                 if request.get("record") in (None, record_view(c)["record"])]
        if len(found) != 1:
            return _refused("several_records" if found else "not_found", candidates=[record_view(c) for c in found])
        record, view = found[0], record_view(found[0])
    else:
        record, _, refusal = _find_relation(world, scope, request)
        if refusal:
            return refusal
        view = _relation_view(record)
    return _take_out_record(world, scope, request, Key(*json.loads(record["key"])), view)


def _take_out_record(world, scope, request, target, view):
    by = request["by"]                            # The note goes with it, in the same transaction.
    world.admit(Key(OWNER, "withdrawal:" + by, "novoxpert.withdrawal/1", digest(target.text)[:32], 1),
                "objection", scope, {"withdrawn": target.text, "withdrawn_by": by, "note": request.get("note")},
                {"provider": "person", "verifier": by}, "supported")
    world.withdraw(OWNER, target.store, target.store + "/" + target.record, target.revision)
    return {"ok": True, "status": "withdrawn", "withdrawn_by": by, "target": view}


def _near_question(world, scope, question, decide, source=None, keys=(), told=lambda out: out):
    """(``decide()`` on the records that one question needs, whether that was a slice).

    ``search_limit`` tells of a path that may be far away. The slice holds one such path, if
    any is stored. When it does not count, another one may, and only then all paths are read.
    told: the part of the result that carries the notice.
    """
    from applications.cli.near import MAX_FAR, about_question
    from core.orchestration.composition import search_limit_unknown
    about = about_question(*question, source, keys)
    with world.near(OWNER, scope, about) as sliced:
        out = decide()
    if sliced and about.longer and "search_limit" not in told(out):
        with world.near(OWNER, scope, about_question(*question, source, keys, every_path=True)):
            out = decide()
    if sliced and not about.complete and "search_limit" not in told(out):
        told(out).update(search_limit_unknown(MAX_FAR))
    return out, sliced


def _near_ask(world, scope, request):
    return _near_question(world, scope, request["question"], lambda: _ask(world, scope, request), request.get("source"))[0]


def _draft(world, scope, request):
    from applications.cli.draft import draft
    with world.one_state():
        out, sliced = _near_question(world, scope, request["question"], lambda: draft(world, OWNER, scope, request),
                                     request.get("source"))
        if sliced and out["status"] not in ("already_answered", "conflict"):
            out = draft(world, OWNER, scope, request)         # It is compared with every stored story.
        return dict(out, **_unreadable(world, scope))


def _install(world, scope, request):
    from applications.cli.install import install
    return install(world, OWNER, scope, request, TAUGHT, _teach, _rule_views)


def _pursue(world, scope, request):
    from applications.cli.pursue import pursue
    with world.one_state(writes=True):
        return dict(pursue(world, OWNER, scope, request, _near_ask(world, scope, request)), **_unreadable(world, scope))


def _change(op, command):
    def run(world, scope, request):
        from applications.cli.near import about_command
        # All or nothing: a command has several parts, and what it says must be what it did.
        # ``share`` tries the takeback on a copy, which cannot be made while this one writes.
        whole = nullcontext() if op == "share" else world.one_state(writes=True)
        with whole:
            with world.near(OWNER, scope, about_command(world, op, request)):
                out = command(world, scope, request)
            return dict(out, **_unreadable(world, scope))
    return run


def _share(world, scope, request):
    from applications.cli.share import share
    return share(world, OWNER, scope, TAUGHT, request)


def _receive(world, scope, request):
    from applications.cli.share import receive
    return receive(world, OWNER, scope, TAUGHT, request)


def _crowded(world):
    """Say why a command was slow, when that can be changed."""
    return {} if world.crowded is None else {"read_everything": {"records": world.crowded, "hint": (
        "The answer is right, but the whole journal was read. This scope holds too many records of a form that the "
        "index does not know. Once the owner has withdrawn them, they no longer count.")}}


def stored_graph(request):
    """One command of GRAPH_FIELDS on one existing world journal. No reader is started."""
    op = request["op"]
    if set(request) - GRAPH_FIELDS[op]:
        raise ValueError(f"Unknown field in a {op} request")
    request = {k: v for k, v in request.items() if v is not None}
    scope = _word(request.get("scope", GRAPH_SCOPE), "scope", 200)
    for name, limit in (("source", 200), ("record", 200), ("story", 200), ("reference", 500), ("note", 500),
                        ("origin", 200)):
        if name in request:
            loose = name in ("source", "record") and isinstance(request[name], str)      # Another program chose it.
            _word(request[name].strip() if loose else request[name], name, limit)
    if op not in QUESTIONS:
        _word(request.get(NAMED.get(op, "by")), "name of the person")
        if "from" in request:
            _word(request["from"], "name of the sender")
    if op in QUESTIONS:
        if len(set(_words(request.get("question"), 2, "question"))) != 2:
            raise ValueError("A question names two different people")
        if op == "pursue" and (type(request.get("budget")) is not int or request["budget"] < 0):
            raise ValueError("The budget is a whole number of questions, 0 or more")
    elif op in ("teach", "challenge") and ("story" in request) == ("reference" in request):
        raise ValueError("Name the story the rule comes from, or a general reference, not both")
    elif op == "withdraw" and len(named := {"rule", "relation", "story", "reference", "challenge"} & set(request)) != 1 and (
            named or "record" not in request):
        raise ValueError("Withdraw one rule, one relation, one story, one reference, one challenge or one unreadable record")
    elif op == "withdraw" and "from" in request and "rule" not in request:
        raise ValueError("Only a rule can be withdrawn by its sender")
    elif op == "release" and (len({"story", "reference", "origin"} & set(request)) != 1 or "note" not in request):
        raise ValueError("Release one story, one reference or one origin, and say why in the note")
    if op == "install":
        from applications.cli.install import OPTIONAL, load
        load(_word(request.get("package"), "package"))
        if request.get("also", OPTIONAL[0]) not in OPTIONAL:
            raise ValueError("Only this group can be added: " + ", ".join(OPTIONAL))
    if op in NAMED and any(request.get(flag, True) is not True for flag in ("withdraw", "accept")):
        raise ValueError("A flag is true or left out")
    for name in {"share": ["out"] if "out" in request else [], "receive": ["file"]}.get(op, ()):
        if not isinstance(request.get(name), str) or not Path(request[name]).is_absolute():
            raise ValueError("The file needs an absolute path")
    if "challenge" in request:
        _words(request["challenge"], 3, "rule")
    if "rule" in request or op in ("teach", "challenge", "share"):
        if any("/" in w for w in _words(request.get("rule"), 2 if op == "withdraw" else 3, "rule")):
            raise ValueError("A relation name in a rule cannot hold a slash")
    if "relation" in request or op == "confirm":
        _words(request.get("relation"), 3, "relation")
    elif op == "withdraw" and named and set(request) & ({"source"} if "challenge" in request else {"source", "record"}):
        raise ValueError("A source selects a relation, and a record selects a relation or a challenge")
    path = request.get("world")
    if not isinstance(path, str) or not Path(path).is_absolute():
        raise ValueError("The world journal needs an absolute path")
    out = {"v": 1, "op": op, "scope": scope}
    if not Path(path).is_file():
        return dict(out, **_refused("world_missing"))
    try:
        with World(path) as world:
            commands = {"confirm": _confirm, "teach": _teach, "challenge": _challenge, "withdraw": _withdraw,
                        "release": _release, "share": _share}
            run = _change(op, commands[op]) if op in commands else {
                "ask": _ask_and_suggest, "draft": _draft, "pursue": _pursue, "install": _install, "receive": _receive}[op]
            out.update(run(world, scope, request))
            return dict(out, **(_unreadable(world, scope) if op in ("install", "receive") else {}), **_crowded(world))
    except WrongShape as exc:
        return dict(out, **_refused(exc.reason, problem=str(exc)))
    except (WorldError, sqlite3.Error) as exc:
        return dict(out, **_refused("world_busy" if _busy(exc) else "world_unusable"))


LOCKED = ("database is locked", "database table is locked", "database schema is locked")


def _busy(exc):
    """Did another process keep the journal locked for longer than this one waits?"""
    for error in (exc, exc.__context__):
        if isinstance(error, sqlite3.Error):
            code = getattr(error, "sqlite_errorcode", None)          # Python has it from 3.11 on.
            if code & 0xFF in (5, 6) if code is not None else str(error) in LOCKED:   # SQLITE_BUSY, SQLITE_LOCKED
                return True
    return False


def handle(request, environ=None):
    """One request dictionary in, one result dictionary out. Shared by CLI and editor."""
    if type(request) is not dict or request.get("v") != 1:
        raise ValueError("Unsupported request")
    op = request.get("op")
    if op == "status":
        return status(environ)
    if op == "read":
        return read(request, environ)
    if op in GRAPH_FIELDS:
        return stored_graph(request)
    if op not in ("check", "handoff"):
        raise ValueError("Unknown operation")
    messages = _orders(request["orders"])
    initial = request["initial"]
    if type(initial) is not int or initial < 0:
        raise ValueError("Initial balance must be a nonnegative integer")
    region, fixture = fixture_for(messages)
    reader = fixture if request.get("reader", "fixture") == "fixture" else ErgtReader(environ=environ)
    implementation = request.get("implementation")
    worker = None
    if request.get("execute"):
        if implementation not in IMPLEMENTATIONS:
            raise ValueError("Execution needs an invented implementation to inspect")
        shop = Shop(initial, implementation)
        for message in messages:
            shop.submit(message)
        worker = shop.inspect
    contract = request.get("contract", "shop_local")
    check = service.Check("cli-owner", "shop-retries/v1", initial, region,
                          contract=contract, observed=request.get("observed"),
                          balance_reader=request.get("balance_reader", True),
                          execute=bool(request.get("execute")))
    outcome = service.check_my_fix(check, reader, worker=worker)
    result = outcome.as_dict()
    if op == "handoff":
        data, excluded = service.handoff_preview(
            outcome, check, "Confirm that a retried order is debited once",
            "Deduplicate retried orders by issuer and order number")
        result = {"preview": data.decode("utf-8"), "excluded": excluded,
                  "approval_destination": "local-file",
                  "approval_digest": service.approval_for(data, "local-file")[1],
                  "transmitted": False}
    return result


def read_main(argv):
    """The read command has its own parser, so no rehearsal option can reach it."""
    parser = argparse.ArgumentParser(
        prog="v3.py read", allow_abbrev=False,
        description="Send one text to the local ERGT reader. There is no fixture and no fallback.")
    parser.add_argument("task", choices=sorted(READ_TASKS))
    text = parser.add_mutually_exclusive_group(required=True)
    text.add_argument("--text")
    text.add_argument("--text-file", help="A UTF-8 file, or '-' for standard input")
    parser.add_argument("--gender", action="append", default=[], metavar="NAME=WORD",
                        help="Kinship only. Repeat for every person")
    parser.add_argument("--question", nargs=2, metavar=("FROM", "TO"), help="Kinship only")
    parser.add_argument("--source", help="Name of this text. Default: derived from the text")
    parser.add_argument("--scope", help="Scope of the stored records. Default: the task")
    parser.add_argument("--world", help="World journal file. Without it nothing outlives the command")
    parser.add_argument("--timeout", type=float, default=READ_TIMEOUT, help="Seconds. Default: %(default)s")
    args = parser.parse_args(argv)
    try:
        if args.text is not None:
            body = args.text
        elif args.text_file == "-":
            body = sys.stdin.buffer.read().decode("utf-8-sig")
        else:
            body = Path(args.text_file).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        parser.error("The text could not be read as UTF-8")
    context = {}
    if args.gender:
        pairs = [g.rpartition("=")[::2] for g in args.gender]
        context["genders"] = dict(pairs)
        if len(context["genders"]) != len(pairs):
            parser.error("Give each person one gender")
    if args.question:
        context["question"] = args.question
    request = {"v": 1, "op": "read", "task": args.task, "text": body, "context": context,
               "timeout": args.timeout}
    request.update({k: v for k, v in (("source", args.source), ("scope", args.scope)) if v is not None})
    if args.world is not None:
        request["world"] = str(Path(args.world).absolute())
    try:
        result = handle(request)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["ok"]:
        why = result["reason"] if not result["usable"] else result["stored"]["reason"]
        print(f"read: {result['status']}: {why}", file=sys.stderr)
    return 0 if result["ok"] else 1


def graph_main(op, argv):
    """One command on the stored graph. Its own parser, so no rehearsal or reader option applies."""
    about = {"confirm": "Confirm one stored relation.", "teach": "Teach one composition rule.",
             "install": "Install a package of rules that comes with the program. Every rule is provisional.",
             "challenge": "Say that one stored rule is wrong. It is put under doubt, and nothing is deleted.",
             "ask": "Ask a question of the confirmed relations and taught rules.",
             "draft": "Draft the one missing question when ask finds no answer. Changes nothing.",
             "pursue": "Take one step towards an answer: answer, ask, wait or stop. Stores the goal only.",
             "withdraw": "Withdraw one rule, one relation, one challenge, or one story or reference with all that rests on it.",
             "release": "Let one source count that is on hold because its content equals that of a withdrawn one.",
             "share": "Print one rule as a file for another person: the rule and digests, no text and no name but yours.",
             "receive": "Show what a file from another person would change. Stores it only with --accept."}
    parser = argparse.ArgumentParser(prog="v3.py " + op, allow_abbrev=False, description=about[op])
    parser.add_argument("--world", required=True, help="Existing world journal file")
    parser.add_argument("--scope", help=f"Scope of the records. Default: {GRAPH_SCOPE}")
    if op == "share":
        parser.add_argument("--as", required=True, metavar="NAME", help="Your name in the file. The receiver must give the same")
        parser.add_argument("--withdraw", action="store_const", const=True,
                            help="Take back everything that you ever shared of this rule")
        parser.add_argument("--out", metavar="FILE", help="Also write the file. An existing one is never overwritten")
    elif op == "receive":
        parser.add_argument("--file", required=True, help="The file that the other person sent")
        parser.add_argument("--from", required=True, metavar="NAME", help="Who sent it, as you know it. Not verified")
        parser.add_argument("--accept", action="store_const", const=True, help="Store it. Without this nothing is written")
    elif op not in QUESTIONS:
        parser.add_argument("--by", required=True, metavar="NAME", help="Who supplies this. Recorded, not verified")
        parser.add_argument("--note", required=op == "release", help="A short reason, recorded with the name")
    if op in QUESTIONS:
        parser.add_argument("--question", nargs=2, metavar=("FROM", "TO"), required=True)
        parser.add_argument("--source", help="Use the relations of this one story only")
    if op == "install":
        parser.add_argument("--package", required=True, help="Name of the package, for example family-rules-1")
        parser.add_argument("--also", choices=("usual",), help="Add the rules that fail in some real families")
    if op == "pursue":
        parser.add_argument("--budget", type=int, required=True, help="Questions that this goal may ask in total")
    if op in ("teach", "challenge", "share"):
        parser.add_argument("--rule", nargs=3, metavar=("FIRST", "SECOND", "RESULT"), required=True)
    if op in ("teach", "challenge"):
        origin = parser.add_mutually_exclusive_group(required=True)
        origin.add_argument("--story", help="The stored story (its source name) that this comes from")
        origin.add_argument("--reference", help="A general reference, when it comes from no story")
    if op == "release":
        target = parser.add_mutually_exclusive_group(required=True)
        target.add_argument("--story", help="The story on hold")
        target.add_argument("--reference", help="The general reference on hold")
        target.add_argument("--origin", help="The origin, as ask and withdraw print it")
    if op in ("confirm", "withdraw"):
        target = parser.add_mutually_exclusive_group(required=op == "confirm")
        target.add_argument("--relation", nargs=3, metavar=("HEAD", "RELATION", "TAIL"))
        if op == "withdraw":
            target.add_argument("--rule", nargs=2, metavar=("FIRST", "SECOND"))
            parser.add_argument("--from", metavar="NAME", help="With --rule: only what came in a file from this person")
            target.add_argument("--challenge", nargs=3, metavar=("FIRST", "SECOND", "RESULT"),
                                help="One challenge against this rule")
            target.add_argument("--story", help="A story, with its renamed copies and the rules taught on it")
            target.add_argument("--reference", help="A general reference, with the rules taught from it")
        parser.add_argument("--source", help="Story of the relation, when several hold it")
        parser.add_argument("--record", help="Record name, when several readers reported it. Alone, with withdraw: an unreadable record")
    args = vars(parser.parse_args(argv))
    for name in ("world", "file", "out"):
        if args.get(name) is not None:
            args[name] = str(Path(args[name]).absolute())
    try:
        result = handle({"v": 1, "op": op, **{k: v for k, v in args.items() if v is not None}})
    except ValueError as exc:
        parser.error(str(exc))
    if op == "share" and result["ok"]:            # The person sees exactly what leaves this computer.
        print(result["file"])
        print(f"share: {result['status']} as {result['as']}, " + ("written" if result["written"] else "not written to a file")
              + (f", {result['left_out']} teachings left out" if result["left_out"] else ""), file=sys.stderr)
        if "hint" in result:                      # For this person only, so it is not in the file.
            print("share: " + result["hint"], file=sys.stderr)
        return 0
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["ok"]:
        print(f"{op}: refused: {result['reason']}", file=sys.stderr)
    return 0 if result["ok"] else 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "read":
        return read_main(argv[1:])
    if argv and argv[0] in GRAPH_FIELDS:
        return graph_main(argv[0], argv[1:])
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("op", choices=("status", "check", "handoff"))
    parser.add_argument("--initial", type=int, default=1000)
    parser.add_argument("--order", action="append", default=[],
                        help="issuer:number:amount[:endpoint]; use '?' for an unknown issuer")
    parser.add_argument("--observed", type=int)
    parser.add_argument("--contract", choices=("shop_local", "global", "withdrawn"),
                        default="shop_local")
    parser.add_argument("--reader", choices=("fixture", "real"), default="fixture")
    parser.add_argument("--execute", action="store_true",
                        help="Dispatch one inspection of an invented shop (never a real one)")
    parser.add_argument("--implementation", choices=IMPLEMENTATIONS)
    args = parser.parse_args(argv)
    orders = []
    for text in args.order or ["shop-a:27:100", "shop-a:27:100"]:
        parts = text.split(":")
        if len(parts) not in (3, 4):
            parser.error("Use issuer:number:amount[:endpoint]")
        orders.append([None if parts[0] == "?" else parts[0], int(parts[1]), int(parts[2]),
                       parts[3] if len(parts) == 4 else "api"])
    request = {"v": 1, "op": args.op, "orders": orders, "initial": args.initial,
               "observed": args.observed, "reader": args.reader, "execute": args.execute,
               "implementation": args.implementation,
               "contract": None if args.contract == "withdrawn" else args.contract}
    try:
        print(json.dumps(handle(request), indent=2, sort_keys=True))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
