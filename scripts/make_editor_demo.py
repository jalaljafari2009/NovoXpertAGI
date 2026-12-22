# SPDX-License-Identifier: MIT
"""Create a new throwaway Git project with an observable Python boundary change."""
from pathlib import Path
import argparse
import os
import subprocess

ORIGINAL = '''def eligible(amount):
    """Zero-price orders are allowed."""
    if amount < 0:
        return False
    return True


def test_free_order():
    assert eligible(0)
'''


def create(folder):
    folder = folder.resolve()
    # Nobody's existing files or Git metadata may be modified.
    folder.mkdir(mode=0o700, exist_ok=False)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")

    def git(*args):
        subprocess.run(["git", "-c", "user.name=NovoXpertAGI contributors",
                        "-c", "user.email=contributors@novoxpertagi.invalid",
                        "-c", "core.hooksPath=" + os.devnull, *args],
                       check=True, cwd=folder, env=env)

    git("init", "--quiet")
    file = folder / "orders.py"
    file.write_text(ORIGINAL, encoding="utf-8")
    git("add", "--", "orders.py")
    git("commit", "-qm", "Accept zero-price orders")
    file.write_text(ORIGINAL.replace("amount < 0", "amount <= 0"), encoding="utf-8")
    print("Open this trusted example folder in VS Code and review orders.py")
    print(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    create(parser.parse_args().new_directory)
