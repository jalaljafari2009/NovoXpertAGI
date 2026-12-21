"""Plan or add the twelve local NovoXpertAGI checkouts. No network required."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = REPO.parent / "NovoXpertAGI-worktrees"
BRANCHES = {
    "wt-foundation": "feat/foundation",
    "wt-world-model": "feat/world-model",
    "wt-learning": "feat/learning",
    "wt-reasoning": "feat/reasoning",
    "wt-causality": "research/causality",
    "wt-agents": "feat/agents",
    "wt-network": "feat/network",
    "wt-privacy": "feat/privacy",
    "wt-verification": "feat/verification",
    "wt-benchmarks": "research/benchmarks",
    "wt-desktop": "feat/desktop",
    "wt-papers": "docs/research-papers",
}


def git(*args, cwd=REPO):
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True)
    if result.returncode:
        raise RuntimeError(os.fsdecode(result.stderr).strip() or "Git command failed")
    return os.fsdecode(result.stdout)


def top(directory):
    return Path(git("rev-parse", "--show-toplevel", cwd=directory).rstrip("\n")).resolve()


def registered():
    """Read path records without splitting spaces or quoted non-ASCII names."""
    for record in git("worktree", "list", "--porcelain", "-z").split("\0\0"):
        if not record:
            continue
        fields = dict(s.partition(" ")[::2] for s in record.split("\0"))
        path = Path(fields["worktree"]).resolve()
        yield path, fields.get("branch", "").removeprefix("refs/heads/")


def plan(root):
    if top(REPO) != REPO:
        raise RuntimeError("Run this script from a Git checkout of NovoXpertAGI.")
    occupied = dict(registered())
    refs = set(git("for-each-ref", "--format=%(refname)", "refs/heads/",
                   "refs/remotes/origin/").splitlines())
    base = next((ref for ref in ("refs/heads/main", "refs/remotes/origin/main")
                 if ref in refs), None)
    if root.exists() and not root.is_dir():
        raise RuntimeError(f"Expected a directory at {root}")
    if any(root.is_relative_to(p) for p in occupied):
        raise RuntimeError("Choose a root outside the repository and its worktrees.")
    for name, branch in BRANCHES.items():
        path = root / name
        if path.is_symlink():
            raise RuntimeError(f"Refusing a symbolic link at {path}")
        if path in occupied:
            if (occupied[path] != branch or not path.is_dir()
                    or not (path / ".git").is_file() or top(path) != path):
                raise RuntimeError(f"Conflicting or missing registered checkout at {path}")
            yield "keep", branch, path, ()
            continue
        if path.exists() or any(p.is_relative_to(path) for p in occupied):
            raise RuntimeError(f"Refusing to reuse an existing path at {path}")
        if branch in occupied.values():
            raise RuntimeError(f"{branch} is already checked out elsewhere")
        upstream = f"refs/remotes/origin/{branch}"
        if f"refs/heads/{branch}" in refs:
            yield "local", branch, path, (str(path), branch)
        elif upstream in refs:
            yield "track", branch, path, ("--track", "-b", branch, str(path), upstream)
        elif base:
            yield "new", branch, path, ("--no-track", "-b", branch, str(path), base)
        else:
            raise RuntimeError("Commit main or fetch origin/main before creating worktrees.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT,
                        help="Parent of the linked checkouts (default: %(default)s)")
    parser.add_argument("--apply", action="store_true", help="Create missing checkouts")
    args = parser.parse_args()
    try:
        root = args.root.expanduser().resolve()
        actions = list(plan(root))  # Check the whole layout before creating anything.
        for action, branch, path, command in actions:
            print(f"{action:5}  {branch:22}  {path}", flush=True)
            if command and args.apply:
                root.mkdir(parents=True, exist_ok=True)
                git("worktree", "add", *command)
        if not args.apply:
            print("Dry run. Use --apply to create missing worktrees.")
        return 0
    except (OSError, RuntimeError) as exc:
        print(f"Stopped. {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
