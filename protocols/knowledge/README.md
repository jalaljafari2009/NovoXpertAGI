# Claim records

**Proposed component contract** · [Architecture paper](../../research/papers/architecture.md)

State what someone believes to be true, under what conditions and with what evidence.

| Contract | Requirement |
|---|---|
| Input | A versioned claim ID, proposition, scope, exclusions, evidence links, source attribution, rights and optional supersession reference. |
| Output | A claim with typed `supports` and `contradicts` links and a list of unresolved references. |
| Boundary | Preserve the distinction between a proposal and a tested observation. A proposed effect cannot establish completion of a plan. Missing publication rights block release. |

## First acceptance test

Import two claims with identical wording but different language scopes. Attach a conflicting test to just one claim. Verify that both scopes and the exact target of the objection survive a round trip.

See also [knowledge assessment](../../core/knowledge/README.md) and [evidence records](../../protocols/evidence/README.md).
