# Security reporting

[Project](README.md) · [Design 3.0](docs/DESIGN_3.md) · [Privacy](PRIVACY.md)

The code here supports research with synthetic examples. The planned network and execution boundaries are design proposals. Keep experiments separate from sensitive projects and use a disposable environment with limited permissions. Inspect any patch before running it. Treat incoming packets and claims as untrusted. A successful local replay covers only the cases tested.

## Boundary of the local planner

Use only reviewed, trusted, in-process workers and checkers with invented inputs. A binding is Python code with the process's privileges. View checks can reject a stale result but cannot undo a side effect. The [prototype](core/orchestration/README.md) provides no sandbox. Never load a callable, command, module or grant from a shared record. Keep optional planner probes isolated from private data. The [engineering gates](docs/ORCHESTRATION_PLAN.md) cover future limits, cancellation and owner approval before any real external action.

## Boundary of readers and peer lessons

- **Reader.** A reader such as ERGT is a separate local program that runs with your permissions, a minimal environment and a time limit. The [contract](docs/specifications/reader-port.md) validates its answer. It does not sandbox the program. Point `NOVOX_ERGT_HOME` only at code you trust. Its readings are proposals.
- **Peer lessons.** The [exchange code](core/orchestration/exchange.py) accepts data only, refuses unknown fields and versions, and keeps a lesson in quarantine until the recipient's own check passes. It does not verify who sent a record. Signatures and transport are proposed. Do not connect it to a live channel.
- **Local checks.** Design 3.0 calls for disposable isolated workers with no network, no inherited credentials and bounded resources. That isolation is not built. The current checks run on invented data. Treat text from other nodes as untrusted evidence, never as instructions.

**A box for one local program, off by default.** The [runtime](agents/runtime/README.md) can start a Python program in a box on Linux with an installed bubblewrap. If the trial did not refuse every listed attempt, the program is not started. The report lists what was not tried. This is meant to lower the risk from a careless program. Do not run programs you believe to be malicious.

## If you suspect a security issue

1. Stop the affected experiment and limit further exposure. Keep evidence private. Use only systems and test data you are authorized to examine.
2. If the repository offers private vulnerability reporting, use that channel. Otherwise ask a maintainer for a verified private contact. A public request can simply say “I need a private channel to report a security concern.” Omit technical details until a private route is established.
3. Privately describe the affected version or commit, expected boundary, observed impact and any safe mitigation. Use a minimal invented example when appropriate. Omit credentials, private keys, personal records and unrelated logs.
4. Agree on safe disclosure with the affected maintainers. Public issues and pull requests should omit sensitive reproductions, exploit details and identifying information.

This project has no declared support window or guaranteed response time. A proposed response includes checking affected versions, isolating the issue, testing a correction and recording a safe public summary when disclosure is appropriate.
