"""python -B run_modes.py MODE[=FOLDER]...      Several modes one after another, finished steps are skipped, each followed by the second computation. For the admission slot: one command, one slot."""
from common_integ import *
if __name__ == "__main__":
    failed = []
    for arg in sys.argv[1:]:
        mode, _, name = arg.partition("=")                                 # FOLDER: another output folder in integ, for a repeat that keeps the first run
        base = [str(INTEG / name)] if name else []
        for c in (["drive_integ.py", "all", mode, *base], ["verify_integ.py", mode, *base]):
            if subprocess.run([sys.executable, "-B", str(CODE / c[0]), *c[1:]], stdin=subprocess.DEVNULL).returncode:
                failed.append(" ".join(c))
                break
    print("failed:", failed)
    sys.exit(bool(failed))
