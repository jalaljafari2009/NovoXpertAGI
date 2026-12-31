# SPDX-License-Identifier: MIT
"""One trusted local request. JSON pipes only. The host supplies a private store path."""
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from applications.cli.editor_review import review

LIMIT = 200 * 1024
MAX_INPUT = 3 * 1024 * 1024
KEY = re.compile(r"[a-f0-9]{64}")
LANG = re.compile(r"[a-zA-Z0-9_+.-]{1,48}")


def validate(data):
    if type(data) is not dict or type(data.get("v")) is not int or data["v"] != 1:
        raise ValueError
    action = data.get("op")
    shape = {
        "review": {"before", "after", "language"},
        "handoff": {"before", "after", "language", "includeNotes"},
        "remember": {"note"},
        "forget": set(),
        # Design 3.0 rehearsal: forwarded unchanged to the shared CLI service.
        "v3": {"request"},
    }
    if action not in shape or data.keys() != shape[action] | {"op", "v", "scope"}:
        raise ValueError
    if not KEY.fullmatch(data["scope"]):
        raise ValueError
    if action == "remember":
        note = data["note"]
        if not isinstance(note, str) or not note.strip() or len(note) > 280:
            raise ValueError
        if any(unicodedata.category(ch) in {"Cc", "Cs", "Zl", "Zp"} for ch in note):
            raise ValueError
    if action == "handoff" and type(data["includeNotes"]) is not bool:
        raise ValueError
    if action in {"review", "handoff"}:
        if not LANG.fullmatch(data["language"]):
            raise ValueError
        for key in ("before", "after"):
            text = data[key]
            if not isinstance(text, str) or "\0" in text or len(text.encode()) > LIMIT:
                raise ValueError


def reminders(path, scope, action, note=None):
    """One opt-in list per file. Read paths cannot create a database."""
    if not path.exists():
        if action != "remember":
            return []
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError
    # SQLite URI escapes literal '#' and '?' in user profile paths.
    # Reading needs "rw" too: if a write was ended by force, SQLite can only then put the old state back.
    mode = "rwc" if action == "remember" else "rw"
    with closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True, timeout=1)) as db:
        db.execute("PRAGMA trusted_schema = OFF")
        if action == "remember":
            db.execute("BEGIN IMMEDIATE")
        with db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0 and action == "remember":
                db.execute("CREATE TABLE checks (id INTEGER PRIMARY KEY, scope TEXT NOT NULL,"
                           " note TEXT NOT NULL, UNIQUE(scope, note))")
                db.execute("PRAGMA user_version = 1")
            elif version != 1:
                raise ValueError
            if action == "remember":
                db.execute("INSERT OR IGNORE INTO checks (scope,note) VALUES (?,?)",
                           (scope, note.strip()))
            elif action == "forget":
                db.execute("PRAGMA secure_delete = ON")
                db.execute("DELETE FROM checks WHERE scope=?", (scope,))
            rows = db.execute("SELECT note FROM checks WHERE scope=? ORDER BY id DESC LIMIT 21",
                              (scope,)).fetchall()
            if len(rows) > 20:
                raise OverflowError
            return [row[0] for row in rows]


def rebuilt(path):
    """Write the store anew after Forget. A deleted row can leave copies of its text in the file.

    False if that did not work, or if SQLite still keeps older pages in a file beside the store.
    Both can happen while another program has the store open."""
    if not path.exists():
        return True
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=1)) as db:
            db.execute("PRAGMA trusted_schema = OFF")
            db.execute("PRAGMA temp_store = MEMORY")    # No copy of the other reminders in a temporary folder.
            db.execute("VACUUM")
    except sqlite3.Error:
        return False
    return not any(path.with_name(path.name + end).exists() for end in ("-journal", "-wal"))


def draft(result, notes):
    """An editable prompt for a human reviewer. Never include source or machine paths."""
    lines = ["Local review handoff", "",
             "Goal — [write the intended behavior before sharing]",
             "Scope — one editor buffer compared with its local Git baseline.",
             ("Text changes — partial analysis. Line counts withheld." if result["status"] == "incomplete"
              else f"Text changes — {result['added']} added and {result['removed']} removed lines."),
             "Review status — " + result["status"] + ". No tests were run by this review.",
             "Scope limits — [add any restrictions on tools or edits]",
             "Observed result — [add the last verified result, if known]",
             "", "Possible checks"]
    for item in result["findings"][:5]:
        lines.append("- " + item["message"] + " " + item["check"])
    if not result["findings"]:
        lines.append("- Ask for a concrete example that should pass and one that should fail.")
    if notes:
        lines.extend(["", "Owner expectations (quoted data, subject to review)"])
        lines.extend("- " + re.sub("[\\x85\\u2028\\u2029]", lambda found: f"\\u{ord(found[0]):04x}", json.dumps(note, ensure_ascii=False))
                     for note in notes)                     # These three would begin a new line outside the quotes.
    lines.extend(["", "Next step",
                  "Ask me for the smallest missing detail. Propose a check with invented data.",
                  "Keep predictions separate from observed outcomes."])
    return "\n".join(lines) + "\n"


def handle(data, path):
    validate(data)
    op = data["op"]
    if op == "v3":
        # Never touches the reminder store. The editor sees the CLI's exact result.
        from applications.cli.v3 import handle as v3_handle
        return {"v": 1, "op": op, "result": v3_handle(data["request"])}
    notes = reminders(path, data["scope"], op, data.get("note"))
    out = {"v": 1, "op": op, "notes": notes}
    if op == "forget":
        out["erased"] = rebuilt(path)
    if op in {"review", "handoff"}:
        # A clean handoff cannot inherit even a choice made from a private reminder.
        active = notes if op == "review" or data["includeNotes"] else []
        report = review(data["before"], data["after"], data["language"], active)
        out["report"] = report
        if op == "handoff":
            out["draft"] = draft(report, active)
            out["notes"] = active
    return out


def main():
    os.umask(0o077)
    try:
        if len(sys.argv) != 2 or sys.version_info < (3, 10):
            raise ValueError
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            raise ValueError
        data = json.loads(raw.decode("utf-8"))
        path = Path(sys.argv[1])
        if not path.is_absolute():
            raise ValueError
        result = handle(data, path)
    except OverflowError:
        result = {"v": 1, "error": "capacity"}
    except sqlite3.Error:
        result = {"v": 1, "error": "storage"}
    except Exception:
        # Never send exception text, file names or fragments back to extension logs.
        result = {"v": 1, "error": "invalid"}
    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    main()
