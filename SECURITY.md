# Security reporting

[Project](README.md) · [Privacy](PRIVACY.md)

The code here supports research with synthetic examples. The planned network and execution boundaries are design proposals. Keep experiments separate from sensitive projects and use a disposable environment with limited permissions. Inspect any patch before running it. Treat incoming packets and claims as untrusted. A successful local replay covers only the cases tested.

## Boundary of the local planner

Use only reviewed, trusted, in-process workers and checkers with invented inputs. A binding is Python code with the process's privileges. View checks can reject a stale result but cannot undo a side effect. The [prototype](core/orchestration/README.md) provides no sandbox. Never load a callable, command, module or grant from a shared record. Keep optional planner probes isolated from private data. The [engineering gates](docs/ORCHESTRATION_PLAN.md) cover future limits, cancellation and owner approval before any real external action.

## If you suspect a security issue

1. Stop the affected experiment and limit further exposure. Keep evidence private. Use only systems and test data you are authorized to examine.
2. If the repository offers private vulnerability reporting, use that channel. Otherwise ask a maintainer for a verified private contact. A public request can simply say “I need a private channel to report a security concern.” Omit technical details until a private route is established.
3. Privately describe the affected version or commit, expected boundary, observed impact and any safe mitigation. Use a minimal invented example when appropriate. Omit credentials, private keys, personal records and unrelated logs.
4. Agree on safe disclosure with the affected maintainers. Public issues and pull requests should omit sensitive reproductions, exploit details and identifying information.

This project has no declared support window or guaranteed response time. A proposed response includes checking affected versions, isolating the issue, testing a correction and recording a safe public summary when disclosure is appropriate.
