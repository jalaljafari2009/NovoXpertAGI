# M5 exchange claim · format and privacy tests

[Exchange boundary](README.md) · [Engineering plan, M5](../ORCHESTRATION_PLAN.md) · [exchange.py](../../core/orchestration/exchange.py) · [Integration tests](../../tests/integration/test_exchange.py) · [Privacy tests](../../tests/privacy/test_exchange_privacy.py) · [Data boundaries](../../privacy/data-boundaries/README.md) · [Consent](../../privacy/consent/README.md)

**Status: proposed (task T14).** This page needs the owner's approval before T15 starts. It grants no authority to enable transport, contact a peer, publish a record or connect a model. Nothing here is sent anywhere.

A smaller format is in use beside this one: [share one rule](shared-rule.md) carries a composition rule in a file and names what it reuses from here.

This page separates three things. **Implemented** means `exchange.py` does it today and a test pins it. **Proposed** means M5 should add it. **Open** means the owner has to decide.

## 1. What already exists

`exchange.py` is a data-only seam inside one local world journal. A sender reviews canonical bytes and binds an approval to those bytes and one destination. A recipient validates a record against its own locally configured policy, keeps it in quarantine and activates it only after an explicit `True` from a recipient-owned check. Withdrawal floors and revision high-water marks survive restarts. There is no transport, no signature and no identity verification. The caller passes an already authenticated publisher string.

## 2. Claim format, version 1 (implemented)

Schema identifier: `novoxpert.exchange/1`. A record is a JSON object. Its exact bytes are `json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True)` encoded as UTF-8 (`world.canonical`). Non-ASCII text therefore appears as `\uXXXX` escapes.

| Field | Kinds | Type and rule (enforced by `Policy.valid`) |
|---|---|---|
| `schema` | both | Must be in the recipient's locally configured set. Unknown versions are refused |
| `kind` | both | `lesson` or `withdrawal` |
| `publisher` | both | Must equal the authenticated publisher passed by the caller and have a recipient `ScopePolicy` |
| `lineage` | both | Must be in the policy's allowed lineages for that publisher and scope |
| `revision` | both | Integer (not `bool`) in 1 to 2<sup>31</sup>−1 |
| `scope` | both | Must name a scope the recipient configured for that publisher |
| `evidence` | lesson | Nonempty string. **Not yet restricted in content or size** |
| `key_fields` | lesson | Nonempty list of distinct names, each one a field the recipient's policy declares |

A withdrawal carries exactly the six base fields. A lesson carries exactly the base fields plus `evidence` and `key_fields`. Any other key, including `code`, is refused. Field types for the items a lesson classifies (`text`, `int`) come from the recipient's policy, never from the record.

**Identity of a claim.** `(publisher, lineage, scope)` names a claim. `revision` orders its versions. The recipient stores one row per `(owner, publisher, lineage, scope)` with the highest lesson revision (`high`), the withdrawal floor (`revoked`), the current quarantined or active copy and an `active` flag.

### Versioning

The version lives in `schema`. A recipient lists the formats it understands in its own `Policy(schemas=...)`. It never learns a format from a peer. A new field or meaning requires a new schema string such as `novoxpert.exchange/2`, review of this page and new tests. A receiver that does not list `/2` refuses it as `rejected`. There is no negotiation and no fallback.

### Digests and signatures

The approval is `(destination, digest)`. The digest is the SHA-256 of the canonical JSON list `[destination, sha256(preview bytes)]`, so relabelling an approval for another destination voids it. It binds an owner's decision to exact bytes and one destination. **It is a digest, not a signature.** It proves neither identity, consent nor rights. `exchange.py` has no signing key and verifies no signature. Proposed: before any real transport, a separately reviewed layer authenticates the publisher and passes the result as `authenticated_publisher`. The claim format itself stays unsigned so that the same bytes can be carried by hand, by file or by a future authenticated channel.

## 3. Receiving, withdrawal and replay (implemented)

| Arrival | Condition | Result |
|---|---|---|
| Any record | Fails `Policy.valid` or the publisher does not match the authenticated caller | `rejected`, nothing stored |
| Withdrawal | `revision <= revoked` | `stale` |
| Withdrawal | `revision >= high` | `withdrawn`. The current copy is cleared and deactivated |
| Withdrawal | `revision < high` | `withdrawn`. The floor rises, the newer lesson stays |
| Lesson | `revision <= revoked` or `revision < high` | `stale` |
| Lesson | `revision == high` and identical bytes | `duplicate` |
| Lesson | `revision == high` and different content | `conflict`. The claim is suspended until a higher revision arrives |
| Lesson | `revision > high` | `quarantined`. Inactive until review |

**Replay protection** is a per-claim monotonic floor, not a nonce or a clock. A withdrawal that arrives before its lesson still blocks every lesson at or below its revision, also after a restart. A replay of an old revision is `stale`. Withdrawing one publisher's lineage never affects another publisher's copy in the same scope. Status strings are fixed. A rejection never echoes record content.

**What still stands after a withdrawal.** A withdrawal stops only the copy that `exchange.py` keeps. If the recipient also stored the lesson as a record of the journal, under `peer:<publisher>` and the lineage, that record goes on counting. The reply to the withdrawal names it in `still_stands`, with its state, the origins it rests on and the arguments with which `world.withdraw` removes it. That call knows no scope and takes every revision up to the given one, so `also_removes` names the other records that would go or no longer count with it. Usually it is empty. Nothing is removed by itself. An empty list does not cover a lesson that was stored under another name. In the other direction nothing is passed on: `world.revoke_root` in the journal does not reach the exchange, which goes on answering with the lesson until the withdrawal arrives.

**Activation.** `Recipient.review` passes a deep copy to a recipient-owned check. Only the value `True` activates. If the stored copy changed while the check ran, activation is refused. `classify` uses only an active record and the recipient's own field types.

## 4. What never leaves an owner

The following never enter a claim. Items marked *enforced* are blocked by the closed field allowlist today. Items marked *proposed* need the content checks in section 5.

- Permissions, grants, capabilities, bindings, live plans, workers and receipts. *Enforced*: no field can carry them as a key. A received publisher identity grants no tool privilege.
- Executable content. *Enforced*: no value is evaluated. `code` and every other unknown key is refused.
- Raw prompts, transcripts, source files, notes and reminders from the editor store. *Enforced as keys. Proposed as content*: `evidence` is free text today.
- File paths, repository names, user names, commit IDs and machine identifiers. *Proposed*: `evidence` can carry them today.
- The recipient's policy, trust decisions and local check results. *Enforced*: they are local configuration and journal state and are never serialized into a record.

A withdrawal cannot recall copies already made elsewhere. The owner preview must say so.

## 5. Privacy tests

**Existing today** in [test_exchange.py](../../tests/integration/test_exchange.py) (G6, twelve tests): restart survival, withdrawal before delivery, what still stands after a withdrawal and what its removal would take along, a newer revision and another scope that do not fall under it, an early withdrawal that keeps a later lesson inactive, stale replay after a restart, independent lineages, a failed check with conflict and eight malformed deltas, and export binding to bytes and destination. [test_export_approval.py](../../tests/privacy/test_export_approval.py) checks that relabelling the destination voids an approval on each route.

**Added with this proposal, passing on current code. P1 to P9 needed no behaviour change**, in [test_exchange_privacy.py](../../tests/privacy/test_exchange_privacy.py):

| ID | Test | What it pins |
|---|---|---|
| P1 | `test_extra_private_fields_are_refused_before_export` | A lesson or withdrawal with a planted marker under `note`, `raw_prompt`, `path`, `grant`, `plan` or `code` cannot be prepared |
| P2 | `test_any_byte_change_needs_a_new_approval` | A changed `evidence` or reordered `key_fields` invalidates the approval. A forged digest fails |
| P3 | `test_preview_is_deterministic_ascii` | Key order does not change the preview. Persian digits appear only as ASCII escapes |
| P4 | `test_prepared_copy_is_detached` | Edits to the local record after approval do not reach the prepared copy |
| P5 | `test_only_an_explicit_true_activates` | `1`, `"yes"`, `[True]` and `None` from a check never activate |
| P6 | `test_check_receives_a_copy` | A check that mutates its argument cannot rewrite the stored claim |
| P7 | `test_received_text_is_stored_as_inert_data` | Code-like evidence is stored as a string and never run |
| P8 | `test_replay_after_withdrawal_and_out_of_range_revisions` | Replays after a withdrawal are `stale`. Out-of-range, float and string revisions are refused |
| P9 | `test_rejection_reveals_no_detail` | A refused record returns a fixed status and stores nothing |
| P10 | `test_wrong_json_types_are_rejected_without_raising` | A field of the wrong JSON type is `rejected` and cannot crash the recipient. This one needed a fix in `exchange.py` |

**Proposed for M5 (T15), not written because current code would fail or lacks the feature.** Each needs a behaviour change and its own review.

| ID | Proposed test | Current behaviour |
|---|---|---|
| Q1 | A synthetic private path or planted marker inside `evidence` blocks release. Neither the outgoing buffer nor the refusal names it ([data boundaries](../../privacy/data-boundaries/README.md) first acceptance test) | Accepted. `evidence` is any nonempty string |
| Q2 | A record above a fixed byte limit is refused before preview and on receipt | No size limit. A 1 MB `evidence` is accepted |
| Q3 | A lesson without a `terms` or rights reference is refused | No terms field exists |
| Q4 | `evidence` is a reference to an invented reproducer drawn from an allowlist, not free text | Free text |
| Q5 | A challenge is a separate linked record, so A can disagree with B's reproduction and both survive | Only `lesson` and `withdrawal` exist. See the [replica contract](../../tests/distributed/test_replication.py) |
| Q6 | Three replicas, a partition and duplicate deliveries in any order converge on the same withdrawal floors | Two stores only through one recipient. No partition fixture |
| Q7 | Several claims can be reviewed one at a time and stay active together | `review` refuses unless exactly one unwithdrawn claim is stored, active ones included. A recipient therefore cannot activate a second claim |
| Q8 | Disabling every mirror and replaying the owner-carried file locally yields the same state | No file carrier exists |
| Q9 | A change of destination for an approved record requires a new owner decision recorded under `privacy/consent/` | The digest binds the destination. No consent record |

## 6. Questions for the owner

1. Should `evidence` become a structured reference (Q4) in `novoxpert.exchange/2`, or stay free text with a content filter (Q1)?
2. What byte limit applies (Q2)? The text format in [README.md](README.md) uses 256 bytes. A lesson probably needs more.
3. Is a `terms` field required in version 2, and which values are acceptable?
4. Is a permanently suspended `conflict` until a higher revision the desired rule, or should the owner be able to resolve it locally?
5. Which authentication layer, if any, should T15 assume? The proposal keeps it outside the format and T15 stays transport-free.

## 7. Rollback

This proposal adds one document, a link and one test file. Removing them changes no behaviour. If the owner rejects the format, keep the existing G6 tests and the P tests, because they describe current code.
