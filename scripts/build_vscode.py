# SPDX-License-Identifier: MIT
"""Stage the checked-in editor code and exact native core. Never fetch or publish."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CLIENT = ROOT / "applications/vscode"
RUNTIME = ("applications/cli/editor_review.py", "applications/cli/editor_worker.py",
           "core/__init__.py", "core/orchestration/model.py", "core/orchestration/planning.py",
           "agents/__init__.py", "agents/orchestrator/dispatch.py",
           # Design 3.0 rehearsal, reached through the worker's "v3" operation.
           "applications/cli/v3.py", "core/orchestration/reader.py",
           "core/orchestration/rehearsal.py", "core/orchestration/service.py",
           "core/orchestration/world.py", "core/orchestration/index.py", "core/orchestration/shape.py", "core/orchestration/learning.py")
CLIENT_FILES = ("README.md", "extension.js", "local.js", "media/mark.svg", "media/view.html", "package.json")


def inputs():
    files = {name: CLIENT / name for name in CLIENT_FILES}
    files.update({"runtime/" + name: ROOT / name for name in RUNTIME})
    files["LICENSE"] = ROOT / "LICENSE"
    return files


def verify(vsix):
    expected = inputs()
    expected['LICENSE.txt'] = expected.pop('LICENSE')
    expected['readme.md'] = expected.pop('README.md')
    with ZipFile(vsix) as z:
        if len(z.namelist()) != len(set(z.namelist())) or z.testzip():
            raise SystemExit("Corrupt or duplicate VSIX member")
        allowed = {"extension.vsixmanifest", "[Content_Types].xml"} | {"extension/" + n for n in expected}
        if set(z.namelist()) != allowed:
            raise SystemExit("Unexpected VSIX content " + repr(set(z.namelist()) ^ allowed))
        for name, path in expected.items():
            content = z.read("extension/" + name)
            if name == "package.json":
                if json.loads(content) != json.loads(path.read_bytes()):
                    raise SystemExit("Manifest mismatch")
            elif content != path.read_bytes():
                raise SystemExit("Packaged file differs from checkout " + name)
    print("Verified extension allowlist and packaged sources.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--vsce", default="vsce")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    if not args.verify_only:
        if output.exists() or output.suffix.lower() != ".vsix":
            raise SystemExit("Choose an unused .vsix destination")
        tool = shutil.which(args.vsce)
        if not tool:
            raise SystemExit("A local vsce installation is required for packaging only")
        tool = str(Path(tool).absolute())
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            for name, path in inputs().items():
                dst = Path(tmp) / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dst)
            (Path(tmp) / ".vscodeignore").write_text(".vscodeignore\n", encoding="ascii")
            subprocess.run([tool, "package", "--no-dependencies",
                            "--no-git-tag-version",
                            "--out", str(output)], cwd=tmp, check=True)
    verify(output)


if __name__ == "__main__":
    main()
