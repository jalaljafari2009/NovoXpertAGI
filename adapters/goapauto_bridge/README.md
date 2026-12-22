# Optional goapauto planner comparison

[Source decisions](../../docs/architecture/SOURCE_MAP.md) · [Pinned file hashes](../../docs/architecture/source-pins.json) · [Bridge](solver.py) · [Probe](../../scripts/interop/check_planners.py)

The bridge gives a local projection to a separately supplied goapauto package and returns a symbolic route. Novo checks the result and owns execution. The default path needs no external dependency.

Use a reviewed source tree with raw, unchanged line endings at revision `13f480351b4b231182886f10c4ffa0b41be2dcdc`. The upstream manifest specifies Python 3.12+ and Pydantic 2.12.5+. The recorded comparison used Python 3.12.16 and Pydantic 2.13.4. Run this in an isolated environment without credentials. The probe stages matching Python source files in a temporary directory. Hash matching identifies a revision and does not sandbox imports or lock transitive dependencies.

```sh
python -B scripts/interop/check_planners.py --goapauto ../goapauto
```

Once you have verified that the installed or local package is exactly the reviewed revision, you can inspect the optional route with the following POSIX example from the Novo root. This direct invocation imports the package on your Python path without checking hashes.

```sh
PYTHONPATH=../goapauto/src python -B scripts/orchestration_demo.py --planner goapauto --check
```

The bridge encodes arbitrary fact labels as local field names. A provider supplies descriptions for hypothetical states, never worker callbacks. Read `expanded` as a backend-specific diagnostic. Counting conventions differ. These tests do not certify external performance, sandboxing or support for arbitrary domain models.
