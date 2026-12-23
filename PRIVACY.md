# Privacy and personal control

[Project](README.md) · [Design 3.0](docs/DESIGN_3.md) · [Security](SECURITY.md)

**A question can be valuable without ever leaving your computer.** We aim to make local use possible without contributing personal data, processing capacity or access to a project.

## What stays private in design 3.0

A node keeps a private journal, the public seed it chose and the peer lessons it reviewed. Raw projects, prompts, hidden tests, identifiers and model replies stay private by default. Only a minimal lesson may leave: typed variables, conditions, predicted effect, counterexample, origin and a way to repeat the check.

| Route | What happens today |
|---|---|
| [Design 3.0 rehearsal](docs/V3.md) | Uses invented shop receipts. The command line and editor keep its records in memory for one run. A handoff preview shows the exact text and names the excluded fields. Nothing is sent. |
| World journal and export | The [library](core/orchestration/world.py) writes one unencrypted local SQLite file where the caller chooses. Approval of an export covers the exact bytes and the destination. Changing either voids it. |
| Questions to a teacher | The budget is zero and no remote teacher is connected. A missing private fact goes to the owner, never to a teacher. |
| [Editor reminders](applications/vscode/README.md) | Plain text in the VS Code profile, saved only when you ask. Erase them per file with the Forget command. |
| Private reader | If the owner sets `NOVOX_ERGT_HOME`, the text to be read goes to that local program. The adapter does not sandbox it. |

## What the orchestration demonstration sees

The [catalogue demonstration](research/experiments/orchestration/README.md) uses invented strings in memory. It prints local traces on request. Treat future traces as private since constraints and decisions can identify a project even without raw files. Keep goal histories, permissions, bindings and rejected drafts on the owner's device. Sharing a claim requires a separate, inspectable approval for the exact outgoing data and destination, which the owner can revoke before sending. Public copies cannot reliably be recalled.

## What the offline skill experiment does

The [reference program](research/experiments/skill-transfer/graph.py) uses invented examples in its demo. The demo keeps its two databases in memory. For other commands the tool can create a local database.

| Operation | What persists |
|---|---|
| Record an observation | A local observation number, a numerical test-suite slot and a process exit code. |
| Learn or replay | The ordered operations, a run number, the local verdict and any reported verdict. The example files stay where you put them. |
| Preview and export | A preview is shown in your terminal. Export creates a local packet with a format version, ordered operations and one verdict. You decide whether to transfer it. |

Even the order of operations can reveal a private workflow. Terminal history, backup copies, shared directories and delivery metadata can reveal further details. Treat local databases and pilot measurements as private. The experiment provides no encrypted vault, identity verification or guarantee of anonymity.

## Rules we propose for future clients

- Ask separately before retaining conversations, contacting an external model, sharing knowledge with a named audience or offering computation. Refusal must leave independent local use available.
- Show the exact proposed content, audience, permissions and known retention terms. If these change, request a new decision. Keep raw prompts, source code, secrets and identifying examples out of public packets.
- Support inspection, export and deletion of local history. Let people stop future sharing. Before publication, explain that previously distributed copies can persist.
- Check the rights and consent of affected people. Prefer an invented example or a narrower claim. If rights are unclear, keep the finding local.
