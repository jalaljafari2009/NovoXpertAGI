"""Exercise the worktree bootstrapper in disposable, offline Git repositories."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[2] / "scripts" / "worktrees.py"


@unittest.skipUnless(shutil.which("git"), "Git is required to create worktrees")
class WorktreeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.repo = self.base / "project"
        self.default = self.base / "NovoXpertAGI-worktrees"
        (self.repo / "scripts").mkdir(parents=True)
        shutil.copyfile(SOURCE, self.repo / "scripts" / SOURCE.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.invalid",
                        GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.invalid")
        self.git("init", "-q", "-b", "main")
        self.git("add", "scripts")
        self.git("commit", "-qm", "bootstrap")

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *args], cwd=cwd or self.repo,
                                       env=self.env, text=True).strip()

    def invoke(self, *args, cwd=None, expect=0):
        p = subprocess.run([sys.executable, "-B", "scripts/worktrees.py", *args],
                           cwd=cwd or self.repo, capture_output=True, text=True, env=self.env)
        self.assertEqual(p.returncode, expect, p.stderr)
        return p.stdout if expect == 0 else p.stderr

    def test_preview_create_and_keep_dirty_checkout(self):
        preview = self.invoke()
        self.assertEqual(preview.count("new  "), 12)
        self.assertFalse(self.default.exists())
        self.assertEqual(self.git("branch", "--list", "--format=%(refname:short)"), "main")
        self.invoke("--apply")
        self.assertEqual(len(list(self.default.iterdir())), 12)
        linked = self.default / "wt-papers"
        self.assertEqual(self.git("branch", "--show-current", cwd=linked), "docs/research-papers")
        draft = linked / "scripts" / SOURCE.name
        draft.write_text("local changes", encoding="utf-8")
        self.assertEqual(self.invoke("--apply").count("keep "), 12)
        self.assertEqual(draft.read_text(encoding="utf-8"), "local changes")
        self.assertEqual(self.git("branch", "--show-current"), "main")

    def test_existing_local_and_remote_branches(self):
        self.git("switch", "-q", "-c", "feat/learning")
        self.git("commit", "-qm", "learning", "--allow-empty")
        head = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "main")
        clone = self.base / "clone"
        self.git("clone", "-q", str(self.repo), str(clone))
        self.git("branch", "feat/agents")
        root = self.base / "alternate root"
        self.assertIn("local  feat/agents", self.invoke("--root", root, "--apply"))
        remote = self.base / "clone linked"
        self.assertIn("track  feat/learning",
                      self.invoke("--root", remote, "--apply", cwd=clone))
        linked = remote / "wt-learning"
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=linked), head)
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "@{upstream}", cwd=linked),
                         "origin/feat/learning")
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=remote / "wt-agents"),
                         self.git("rev-parse", "main"))

    def test_collision_prevents_partial_creation(self):
        late = self.default / "wt-papers"
        late.mkdir(parents=True)
        note = late / "keep.txt"
        note.write_text("mine", encoding="utf-8")
        self.assertIn("existing path", self.invoke("--apply", expect=1))
        self.assertEqual(note.read_text(encoding="utf-8"), "mine")
        self.assertEqual(list(self.default.iterdir()), [late])
        self.assertIn("outside", self.invoke("--root", "inside", "--apply", expect=1))
        self.assertFalse((self.repo / "inside").exists())

    def test_existing_checkout_elsewhere_stops_plan(self):
        self.git("worktree", "add", "-q", "-b", "feat/privacy", str(self.base / "other"))
        self.assertIn("already checked out", self.invoke("--apply", expect=1))
        self.assertFalse(self.default.exists())


if __name__ == "__main__":
    unittest.main()
