# Bundled default compactation protocol (v0.1.0)

License: MITNCOAI-1.0 (LicenseRef-MITNCOAI-1.0), the same terms as the repository
`LICENSE` file. Copies and derivatives must retain its notices and Section 2
exclusion.

Use this protocol when a repository has **no** `COMPACTATION.md`. If the repo has
`COMPACTATION.md`, that file wins. This is the standalone fallback core of the
compactation standard, version 0.1.0, and pairs with `SKILL.md`.

1. **Capture before compacting.** Save raw evidence bytes into an append-only,
   content-addressed store before deriving any summary. Record IDs are SHA-256
   of exact bytes. Never rewrite or delete captured objects or earlier ledger
   entries.
2. **Project, do not rewrite.** Active context is a cache. Build a compact
   projection under a named policy with source references, byte coverage, and
   declared omissions. Model-written summaries and projections are derived
   views, never primary evidence.
3. **No silent loss.** Attribute every omission to a policy, a reason, affected
   record IDs, and byte counts. Keep `captured_bytes = referenced_bytes +
   declared_omitted_bytes`. Retain anything a declared policy does not omit.
4. **Rehydrate before deciding or reporting.** Before a fix, gate, model switch,
   or report, retrieve primary (non-derived) records from the store by ID (or an
   exact byte range), hash-verify them, and read the bytes. A claim with no
   rehydrated primary record is `UNVERIFIED`. Citations prove provenance, not
   that the text supports the claim; check support yourself.
5. **Verify before use.** Run `verify` (with `--expect-model <active-model>`)
   before using a projection. On mismatch, do not use it: re-derive with
   `project` from store bytes and policy, and record the integrity incident.
6. **Budget and exit explicitly.** Size the projection to the active model's
   `context_budget` (via `context_fraction` or `max_tokens_total`) using a named
   estimator. `exit_reason` is `green` (no budget cuts and checks pass), `budget`
   (projected view cut to fit declared budget, checks pass), or `stall`
   (integrity/reference/coverage failure). Do not use a `stall` projection;
   re-derive once, and escalate to the human if the same stall repeats with no
   state change. `budget_enforced` is `false` unless an external runtime enforces
   it.
7. **Report with provenance and honesty.** `report` verifies the projection
   first, accepts citations to any primary record in the store (not only records
   in the projection), marks uncited or derived-only claims `UNVERIFIED`, and
   applies policy redaction to displayed evidence. Mark the ~37 percent
   session-management expectation `UNVALIDATED` wherever mentioned.

The bundled CLI (`compactation.py` next to `SKILL.md`) supports `init`,
`capture` (including `--derived`), `project`, `verify` (including
`--expect-model`), `retrieve` (including `--start-byte` and `--end-byte`),
`report` (including `--expect-model`), `ledger`, `context` (logs context-state
events), and `estimate`. If you use it without a repo `COMPACTATION.md`, the
projection and report output shapes follow this template:

```markdown
## Compactation - <scope> (<date>)

Model: <family/name> · Estimator: <name> · Policy: <name> · Status: <green|budget|stall>

Projection: <projection hash>
Coverage: <captured bytes> = <referenced bytes> + <declared omitted bytes>
Records: <id-prefix>:<role> (<projected excerpt bytes> bytes) ...
Omitted: <policy> - <reason> - <ids> - <bytes> bytes
Redactions: <pattern> - <count>
Token estimate: <before> -> <after> (<percent> saved, estimate only)

Rehydrated for decisions: <id-prefix> ...
Integrity: verified
UNVERIFIED: <claims without primary rehydrated evidence, with what was attempted>

Validation status: unvalidated (see docs/VALIDATION.md)
```

Field names are stable. `Coverage` counts source bytes of non-context-state
captured records; `Records` byte counts are projected excerpt sizes; `span`
byte offsets index the processed (decoded, redacted, deduplicated) record text.

## Runtime boundary

Durable append-only storage across machines, enforced runtime token budgets,
triggers, isolated verifier contexts, and kill switches are external runtime
capabilities, not properties of Markdown or this CLI. If a capability is
missing, disclose it and reduce the autonomy you claim. Keep `.compactation/`
out of git.
