# Isolated agent runtime

**Proposed component contract, with a first small [box](#the-box) for Linux** · [Architecture paper](../../research/papers/architecture.md)

Run one approved task in a disposable environment with a clear completion or termination reason.

| Contract | Requirement |
|---|---|
| Input | A task ID, approved implementation, read-only inputs, allowed output locations, resource limits and cancellation signal. |
| Output | A completion record containing exit state, resource use and references to staged outputs. |
| Boundary | Enforce time, memory and access limits. Keep writes isolated until a separate decision allows their application. |

## Execution boundary

The [catalogue demonstration](../../scripts/orchestration_demo.py) uses local simulated workers. A production isolation test must run separately. While an action is active, monitor the conditions its skill contract requires to remain true. If one fails, cancel the task, retain the reason and withhold staged outputs from dependent steps.

**In [Design 3.0, section 12](../../docs/DESIGN_3.md#12-computing-and-economic-constraints),** a check also runs without network access or inherited credentials, and an unreviewed peer binary never runs. Beyond the box below, this isolation is proposed. The time limit and reduced environment of a local reader process are not a sandbox.

## The box

[`box.py`](box.py) starts one Python program in a box: **on Linux with bubblewrap in `/usr/bin/bwrap`, for an ordinary user, nowhere else.** On Windows, on macOS and for root the answer is `not_started`. It lowers the risk from a careless program. It is not made for a program that wants to break out.

It was written without a Linux machine. The job `box` in the [workflow](../../.github/workflows/checks.yml) is its only real trial. Without a green run of that job, treat it as untested.

```python
from agents.runtime.box import Limits, Program, run_boxed

report = run_boxed(Program("/path/check.py"), {"case.json": "/path/case.json"}, Limits(wall=10))
print(report.outcome, report.reason, report.stdout)
```

The program sees its own file, its inputs in `/box/in`, the interpreter and `/usr`, all read only. It may write in `/box/work`, which lies in memory and disappears.

**Before each start, a trial of several seconds.** A list of [attempts](box_attempts.py) runs outside, in a box from the same function, and outside again. Only an attempt that worked outside both times and met a named error inside counts as refused. If a required limit did not hold, the program is not started. Before the program itself begins, the runner also compares the namespaces of its box with its own.

| Outcome | Meaning |
|---|---|
| `not_started` | The program did not run. `reason` says why. |
| `ended` | It ended by itself. `exit_code` is its own. |
| `stopped` | A limit ended it. `stopped_by` says which. |
| `runner_failed` | Our own error, or the box ended without an answer. |

`limits` holds one row for each limit: `held`, `failed`, `not_available` or `not_tried`, and how it was tried. `survivors` is 0 only if the kernel reported the end of the box. Otherwise it is unknown.

**What it does not do**

- Memory, open files and file size are limited **per process**. There is no limit for total memory or for the number of processes. Only the time limit ends a program that starts many.
- The size of the work folder needs a bubblewrap with `--size`. Without it the row says `not_available`, and the program still starts unless you require `disk`.
- The network was tried on loopback only. Local services, a graphics card and trained readers were not tried.
- The program can read everything in `/usr` and in the folder of the interpreter.
- A runner that is killed during the trial can leave a folder `novox-box-*` with invented text among the temporary files.
- The limits are set between fork and exec. Do not start a box from a program with many threads.

**Ubuntu 24.04 and later** let only programs with an AppArmor profile make such boxes. Without one the answer is `not_started`. The package `apparmor-profiles` holds a profile for bubblewrap. Loading it is a decision of the machine's owner. The box never does it.

**Tests.** [Decisions](../../tests/unit/test_box.py) on every system, [the box itself](../../tests/unit/test_box_real.py) on Linux, and [planted faults](../../tests/unit/box_faults.py) that take away one guard at a time.

## First acceptance test

Run a fixture that writes to its staging area and then exceeds its time allowance. Terminate it, report the timeout and verify that no staged change appears in the original workspace.

See also [agent permissions](../../agents/permissions/README.md) and [tool registry](../../agents/tools/README.md).
