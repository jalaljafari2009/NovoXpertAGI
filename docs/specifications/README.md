# Exchange boundary

The reader boundary of design 3.0 has its own contract: [ReaderPort](reader-port.md). [Evidence and flow](evidence-and-flow.md) describes how one code reading is admitted, disputed or left open, and the non-learned value-flow reader. The [exchange claim](exchange-claim.md) page describes the lesson and withdrawal records that [exchange.py](../../core/orchestration/exchange.py) already checks inside one local journal, and the M5 additions that await owner approval. [Share one rule](shared-rule.md) describes the file that two people can exchange today with `share` and `receive`. These records serve [section 11 of design 3.0](../DESIGN_3.md#11-a-global-graph-without-a-central-owner). No transport or signature exists. The M4 choice between reuse, investigation and abstention is specified in the [reuse policy](reuse-policy.md) (proposed, awaiting owner approval).

The running [text skill prototype](../../research/experiments/skill-transfer/graph.py) implements only the following local file format. The [lab](../../research/experiments/skill-transfer/lab/README.md) uses its own synthetic registry format. The proposed network records below are a separate design.

## Working format

```json
{"format":"osg-text-1","ops":["ascii_digits","drop_spaces"],"verdict":"pass"}
```

The exact wire bytes are sorted compact ASCII JSON with one final LF, at most 256 bytes. Include only the three keys above. Use a nonempty list of up to three distinct steps, and a single local verdict of `pass` or `fail`. No input data, filename, run ID or free text is allowed. Preview and export create no network transmission. A matching digest binds the reviewed bytes, without proving identity, consent or rights. Receivers rerun on local examples. One local failure marks that combination for review.

| Operation | Exact effect |
|---|---|
| `ascii_digits` | Map U+06F0…06F9 (Extended Arabic-Indic) and U+0660…0669 (Arabic-Indic) digits to ASCII digits. |
| `drop_spaces` | Remove U+0020 only. |
| `strip_edges` | Python `str.strip()`. |
| `casefold` | Python `str.casefold()`. |

## Proposed records

Keep immutable [graph](../../protocols/graph/README.md), [knowledge](../../protocols/knowledge/README.md), [skill](../../protocols/skill/README.md), [experience](../../protocols/experience/README.md) and [evidence](../../protocols/evidence/README.md) records separate. Each proposed release needs an issuer, revision, scope, provenance, terms, relevant dependencies and a reproduction method. A challenge or withdrawal points to a particular revision. Data copied into public channels may persist after withdrawal.

## Local execution boundary

The [orchestration contracts](../../core/orchestration/model.py) are private in-memory types. They add no exchange format. Never serialize a live plan, binding, worker, permission, private receipt or raw task into the shared format. The proposed M5 claim envelope in the [engineering plan](../ORCHESTRATION_PLAN.md) requires independent versioning, review, explicit approval and local replay before any promotion. Older text bundles retain their own rules.
