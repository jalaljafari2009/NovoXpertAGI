"""Run all suites in their own import contexts and verify local documentation links."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "research/experiments/skill-transfer"


def check_links():
    count = 0
    for doc in sorted(ROOT.rglob("*.md")):
        if any(name.startswith(".") or name in {"private", "worktrees"}
               for name in doc.relative_to(ROOT).parts):
            continue
        for dest in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
            if dest.startswith(("https://", "http://", "#")):
                continue
            target = (doc.parent / dest.split("#", 1)[0]).resolve()
            if not target.is_relative_to(ROOT) or not target.exists():
                raise SystemExit(f"Missing or external local target in {doc.name}: {dest}")
            count += 1
    print(f"Checked {count} local documentation links.", flush=True)


def main():
    check_links()
    suites = [(ROOT, "tests/" + name) for name in
              ("unit", "integration", "distributed", "privacy", "reproducibility")]
    suites.extend([(EXPERIMENT, "tests"), (EXPERIMENT / "lab", ".")])
    for cwd, directory in suites:
        if not any((cwd / directory).glob("test_*.py")):
            raise SystemExit(f"Missing tests under {directory}")
        print(f"Suite {(cwd / directory).relative_to(ROOT)}", flush=True)
        result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover",
                                 "-s", directory, "-v"], cwd=cwd)
        if result.returncode:
            raise SystemExit(result.returncode)
    print("All seven suites completed.")


if __name__ == "__main__":
    main()
