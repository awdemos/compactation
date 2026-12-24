# Boundedness proof for the compactation skill

Version 0.1.0 · Canonical source: https://github.com/awdemos/compactation
· Site: https://compactation.dev · License: MITNCOAI-1.0 (LicenseRef-MITNCOAI-1.0)

This document proves a necessity claim about
`skills/compactation/SKILL.md`: to satisfy its own proof obligations, the skill
must be bounded in three ways. It is a design proof, not an experiment. It does
not validate the roughly 37 percent session-management expectation; that figure
remains UNVALIDATED in `docs/VALIDATION.md`.

## Definitions

Let the store `S` be an append-only map from record IDs to bytes, with
`id = sha256(bytes)`. Let a projection `p` be a derived view of records in `S`
under a declared policy. Let a report contain consequential claims `C`.
Records are **primary evidence** unless marked `derived: true` (or recorded
with kind `summary`, `context_state`, or `projection`). Events with
`type: "context_state"` record external context-window events and carry zero
evidence bytes.

Correctness `K` is the conjunction of the skill's checkable obligations
(`SKILL.md` sections 1 through 7):

- **I1 Provenance and primary support:** every consequential claim rendered as
  supported by `report` cites at least one `id` that is a primary (non-derived)
  record in `S`, and `retrieve(id)` (or `store.get_object(id)`) returns bytes
  with `sha256(bytes) = id`. Claims without such a citation, including claims
  citing only derived or context-state records, are labeled `UNVERIFIED`.
- **I2a Byte conservation:** `captured_bytes = referenced_bytes +
  declared_omitted_bytes` over non-context-state records, and every omission
  carries a policy, a reason, affected IDs, and byte counts.
- **I2b ID partition (0.1.0 policies):** `id_accounting` partitions captured
  record IDs into three pairwise disjoint sets (`referenced_only_ids`,
  `partially_omitted_ids`, `fully_omitted_ids`) whose union is all captured
  record IDs. A record with partial-byte loss (redaction, dedupe, or bounds)
  appears in `partially_omitted_ids` and in an omission's affected IDs, so the
  sets themselves are disjoint even when a record is partially cited.
- **I3 Integrity and model binding:** `verify(p, expect_model=m) = pass` implies
  `p.id = sha256(canonical_json(p.core))`, `p.core` re-derives identically from
  store bytes and `policy_object`, object and excerpt hashes match, coverage
  balances, no references are unresolved, `model` is declared (not
  `unspecified`), `model = m` when `m` is supplied, and `id_accounting` is a
  disjoint partition of captured IDs when present. A mismatch makes `p`
  unusable until re-derived, and `report` refuses to render unless verification
  passes.
- **I4 Honest termination:** each projection records `(model, estimator,
  context_budget, budget_enforced, exit_reason)` with `exit_reason` in
  `{green, budget, stall}` and the semantics in `SKILL.md`. An advisory budget
  is not reported as enforced (`budget_enforced` is `false` from the CLI), a
  `stall` projection is not used for decisions, two consecutive identical
  stalls trigger human escalation, and a projection is not silently reused for
  another model.

The three bounds are:

- **B1 Operations:** only `init`, `capture`, `context` (ledger-only), `project`,
  `retrieve`, `verify`, `report`, and `ledger` may touch evidence state (plus
  read-only `estimate`). No captured object is edited, deleted, or re-authored,
  no captured object or earlier ledger entry is rewritten by a tool operation,
  and no derived summary becomes primary evidence.
- **B2 Budget and model:** a named estimator (`utf8_bytes_over_<N>`), a declared
  non-`unspecified` `model` checked by `--expect-model`, a declared
  `context_budget`, a per-record cap (`max_chars_per_record`), a declared
  unpinned token budget (`max_tokens_total` or `context_budget *
  context_fraction`), bounded redaction patterns (conservative regex subset,
  length and count limits, non-expanding replacements), an explicit
  `exit_reason` for every projection, stall escalation, and re-derivation on a
  model switch. Pinned `keep_ids` are an explicit operator override: they bypass
  budget cuts, so bounding total projection size with pins requires the operator
  to bound pinned content.
- **B3 Paths and verification:** hash-verified object reads (`get_object`) for
  I1 and I3, re-derivation for I3, and store-root confinement via
  `guard_output_path()` on all CLI file writers (`project --out`,
  `retrieve --out`, `report --out`) so derived artifacts cannot overwrite
  evidence.

## Lemmas

**Lemma 1: `K` implies B1.** I1 and I2a need a fixed referent for each ID. If an
agent may edit a captured object, `retrieve(id)` returns bytes whose hash is not
`id`, so I1 fails. If tool operations may delete or add records after `p` was
derived, the re-derivation identity in I3 fails: `verify` re-derives `core` from
the store and policy and no longer matches `p`. If a derived summary or a
context-state note may count as primary proof, a claim can pass I1's citation
check without citing raw evidence; excluding derived records from primary
support in I1 is what prevents that promotion. If `report` displayed raw stored
bytes without applying policy redaction, redacted projection excerpts would
still leak through the report; applying the policy's `redact` rules on report
display closes that path. Only B1 rules out these transitions.

**Lemma 2: `K` implies B2.** I4 requires a finite, declared decision for every
projection and forbids silent cross-model reuse. Without a named estimator and
declared budget, "fit to budget" has no checkable meaning. Without a declared
`model` and `expect_model` check, `verify` could pass a projection built for
model A while the agent runs model B: `derive_core` records the model label but
cannot by itself know the caller's current model. Without bounded regex
patterns and non-expanding replacements, a policy could hang or explode on
captured input. Without explicit `exit_reason` and stall semantics, a stalled
derivation loop has no defined stop-and-escalate condition. Only B2 supplies
these inputs and exits. Because pinned `keep_ids` bypass budget cuts, B2 bounds
unpinned budget deterministically and leaves pin size as an explicit,
auditable operator choice.

**Lemma 3: `K` implies B3.** I1 requires that `retrieve(id)` return bytes whose
hash is the ID. If object reads were not hash-verified, tampered bytes would
satisfy the citation syntax without its content binding, and `verify` could not
trust object reads either. Guarded output paths enforce B1 at the tool boundary:
without them, an agent could pass `--out .compactation/ledger.jsonl` (or an
object path) to `project`, `retrieve`, or `report` and overwrite evidence state
through a nominally non-destructive command.

## Theorem

`K` implies `B1 and B2 and B3`.

Contrapositive: remove any one bound and there is an execution that respects
the other rules but violates a proof obligation. Losing B1 destroys immutable
referents or lets derived summaries pass as primary proof. Losing B2 destroys
checkable budget sizing, model binding, or termination. Losing hash-verified
reads breaks I1 and I3, and losing output guards lets derived writes overwrite
the store. Therefore an unbounded skill is incorrect by its own stated
obligations.

## Converse and boundary

Given B1 through B3 **and** an external runtime that supplies durable storage,
hashing, enforcement, isolation, and a kill switch, the invariants are
preserved under tool operations: `capture` fixes referents, `project` computes
deterministic budget-sized projections with declared omissions, `verify`
refuses mismatches, `retrieve` hash-verifies, `report` verifies before rendering
and redacts display under policy rules, and explicit exits stop stalls. The
skill alone cannot claim those runtime capabilities. This matches
`COMPACTATION.md` section "Runtime boundary" and `SKILL.md` section "What this
gives you".

Two boundaries of the model are stated explicitly:

- **Raw filesystem attacker:** an actor with direct write access to the store
  directory outside the CLI can rewrite a coherent ledger prefix (see
  `docs/DESIGN.md` section 10). The CLI's flock, fsync, and append-only code
  paths enforce append-only behavior for tool callers, not against a process
  that ignores the CLI.
- **Citation is provenance, not entailment:** I1 guarantees that cited primary
  bytes exist and hash-match. Whether those bytes logically prove the claim
  text still requires reading them (rule 4 and `SKILL.md`), and human or
  external review supplies that judgment.

So boundedness is necessary for correctness. Sufficiency is conditional on the
runtime the skill explicitly refuses to impersonate.

## Mapping to the standard

| Invariant | Contract rule | Enforcement |
|-----------|---------------|-------------|
| I1 | Rules 1, 4 | `capture` hashing, `derived` flags and kind defaults, `report` store-wide primary-record validation, `retrieve` / `get_object` hash checks |
| I2a / I2b | Rules 2, 3 | Telescoping omission bytes, `coverage.balanced`, `id_accounting` 3-set partition and `verify` check |
| I3 | Rule 5 and model strategy | `verify` identity, store/policy re-derivation, hashes, coverage, `model_declared`, `model_matches`; `report` verify-first refusal |
| I4 | Rule 6 and model strategy | `model`, `estimator`, `context_budget`, `budget_enforced: false`, `exit_reason` (`green`/`budget`/`stall`), stall escalation instruction |
| B1 | Operations contract | Only declared store operations append events or create objects; no object-mutation commands exist |
| B2 | Rule 6 and model strategy | `context_fraction` / `max_tokens_total` budget bytes, `max_chars_per_record`, `safe_redact_pattern` and non-expanding replacement checks, `expect_model` |
| B3 | Runtime boundary | `get_object` SHA-256 verification and `guard_output_path()` on every `--out` writer |

## What this does not prove

This proof says nothing about whether the standard improves session outcomes.
It does not replace the controlled comparison in `docs/VALIDATION.md`, and it
does not turn the 37 percent expectation into a measured result.

Projection schema strings (`schema`) are informational labels: `verify` does
not gate on them, while policy schema selection (`0.1.0` versus legacy
`0.0.1`/`0.0.2`) selects the deterministic derivation function used by both
`project` and `verify`.
