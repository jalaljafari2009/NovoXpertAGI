# Security reporting

**To report a problem privately, use [this form](https://github.com/jalaljafari2009/NovoXpertAGI/security/advisories/new).** Only you and the maintainers can read it. You need a GitHub account.

[Project](README.md) · [Design 3.0](docs/DESIGN_3.md) · [Privacy](PRIVACY.md)

The code here supports research with synthetic examples. The planned network and execution boundaries are design proposals. Keep experiments separate from sensitive projects and use a disposable environment with limited permissions. Inspect any patch before running it. Treat incoming packets and claims as untrusted. A successful local replay covers only the cases tested.

## Boundary of the local planner

Use only reviewed, trusted, in-process workers and checkers with invented inputs. A binding is Python code with the process's privileges. View checks can reject a stale result but cannot undo a side effect. The [prototype](core/orchestration/README.md) provides no sandbox. Never load a callable, command, module or grant from a shared record. Keep optional planner probes isolated from private data. The [engineering gates](docs/ORCHESTRATION_PLAN.md) cover future limits, cancellation and owner approval before any real external action.

## Boundary of readers and peer lessons

- **Reader.** A reader such as ERGT is a separate local program that runs with your permissions, a time limit and only a few harmless environment variables, so it gets no key or token from there. It can still read your files and use your network. The [contract](docs/specifications/reader-port.md) validates its answer. It does not sandbox the program. Point `NOVOX_ERGT_HOME` only at code you trust. Its readings are proposals.
- **Peer lessons.** The [exchange code](core/orchestration/exchange.py) accepts data only, refuses unknown fields and versions, and keeps a lesson in quarantine until the recipient's own check passes. The commands `share` and `receive` carry [one rule in a file](docs/specifications/shared-rule.md). `receive` changes nothing before you add `--accept`. **Neither can tell who really sent a file:** the name after `--from` is what you type. Ask the person over a way you trust. Signatures and transport are proposed. Do not connect it to a live channel.
- **Local checks.** Design 3.0 calls for disposable isolated workers with no network, no inherited credentials and bounded resources. **That isolation is not built.** The current checks run on invented data. A [test](tests/privacy/test_no_network.py) checks that the commands it runs use no network. It is no protection against a program that means harm. Treat text from other nodes as untrusted evidence, never as instructions.

## Signed files (experimental)

**Experimental.** After you accept a key for a name, `receive` refuses new files under it unless ssh-keygen confirms the signature. It then also asks once about every name without a key. Earlier files stay. This does not show who held the key, when, whether the rule was taken back, or whether it is true. The steps are in [Share one rule](docs/specifications/shared-rule.md#sign-files-experimental).

## If you suspect a security issue

1. Stop the affected experiment and limit further exposure. Keep evidence private. Use only systems and test data you are authorized to examine.
2. Use the [private form](https://github.com/jalaljafari2009/NovoXpertAGI/security/advisories/new). If it does not work for you, open a public issue that says only “I need a private channel to report a security concern.” Omit technical details until a private route is established.
3. Privately describe the affected version or commit, expected boundary, observed impact and any safe mitigation. Use a minimal invented example when appropriate. Omit credentials, private keys, personal records and unrelated logs.
4. Agree on safe disclosure with the affected maintainers. Public issues and pull requests should omit sensitive reproductions, exploit details and identifying information.

This project has no declared support window or guaranteed response time. A proposed response includes checking affected versions, isolating the issue, testing a correction and recording a safe public summary when disclosure is appropriate.
