"""Start, talk to and stop site processes. Only processes started here are ever stopped."""
import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE.parent.parent / "lib"))
import heavy
import packet


class Gone(Exception):
    """The process ended while a command was running."""


class Proc:
    def __init__(self, script, folder):
        folder = Path(folder)
        tmp = folder / "tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR") if k in os.environ} | dict(TEMP=str(tmp), TMP=str(tmp), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        self.errors = open(folder / "stderr.txt", "a", encoding="utf-8")
        self.p = subprocess.Popen([sys.executable, "-B", str(CODE / script), str(folder)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.errors, text=True, encoding="utf-8", env=env, cwd=folder)
        hello = self.answer()
        self.pid, self.refused_at_start = hello["pid"], hello["refused"]

    def answer(self):
        line = self.p.stdout.readline()
        if not line:
            self.p.wait()
            raise Gone
        return json.loads(line)

    def __call__(self, do, **k):
        self.p.stdin.write(json.dumps(dict(k, do=do)) + "\n")
        self.p.stdin.flush()
        x = self.answer()
        if not x["ok"]:
            raise RuntimeError(f"{do}: {x['error']}")
        return x.get("value")

    def _gone(self):
        self.p.wait()
        for f in (self.p.stdin, self.p.stdout, self.errors):
            try:
                f.close()
            except OSError:
                pass
        while heavy.start_time(self.pid) is not None:                    # the interpreter behind the launcher
            time.sleep(.01)

    def stop(self):
        try:
            self.p.stdin.close()
        except OSError:
            pass
        self._gone()

    def kill(self):
        self.p.kill()
        self._gone()

    def buried(self):
        """After Gone."""
        self._gone()


def key_of(salt, who):
    return hashlib.sha256(f"{salt}/fixture key/{who}".encode()).hexdigest()


def publisher(salt, who):
    return "pub-" + hashlib.sha256(f"{salt}/publisher/{who}".encode()).hexdigest()[:12]


def make_site(folder, config, register, key):
    folder = Path(folder)
    for d in ("inbox", "outbox", "tmp"):
        (folder / d).mkdir(parents=True, exist_ok=True)
    (folder / "config.json").write_text(json.dumps(config), encoding="utf-8")
    (folder / "register.json").write_text(json.dumps(register), encoding="utf-8")
    (folder / "key.stub").write_text("UNAUTHENTICATED-STUB fixture key, never for real use\n" + key + "\n", encoding="utf-8")


def rid(key):
    """Global name of a rule coordinate, from its first type pair."""
    return "rule-" + hashlib.sha256(f"p01/rule/1|{key[0]}|{key[1]}".encode()).hexdigest()[:16]


def scope_of(slots_keys, worlds, semantics, reader):
    c = [rid(k[0]) for k in slots_keys]
    return "sc-" + packet.digest(["p01/scope/1", sorted(c), semantics, reader])[:32], dict(coordinates=c, worlds=[list(w) for w in worlds], worlds_digest=packet.digest([list(w) for w in worlds]))


def lineage(salt, root):
    return "ev-" + hashlib.sha256(f"{salt}/lineage/{root}".encode()).hexdigest()[:16]


def language(words, inverse, slots, partial, partials=None):
    text = lambda t: {"+".join(k): v for k, v in t.items()}
    return dict(words={w: list(x) for w, x in words.items()}, inverse=dict(inverse), slots=[["+".join(k) for k in s] for s in slots], partial=text(partial), **(dict(partials={s: text(t) for s, t in partials.items()}) if partials else {}))


def swap(source, target):
    """Replace a store by a copy; the file may stay open for a moment after its owner has ended."""
    for n in range(200):
        try:
            Path(str(target) + "-journal").unlink(missing_ok=True)              # left by a killed process; it must never be applied to another file
            shutil.copyfile(source, target)
            return
        except PermissionError:
            time.sleep(.02)
    raise SystemExit("The store stays locked: " + str(target))
