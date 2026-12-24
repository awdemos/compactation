# COMPACTATION.md - Agent Compaction Strategy Standard

Version 0.1.0 · Canonical source: https://github.com/awdemos/compactation
· Site: https://compactation.dev
· License: MITNCOAI-1.0 (LicenseRef-MITNCOAI-1.0;
  https://github.com/awdemos/compactation/blob/main/LICENSE). You may copy,
  modify, and ship this file under that license; copies and substantial
  portions must retain its copyright and permission notices and its Section 2
  exclusion.

## What this file is

This is an open-source standard for assisting agents in managing their
compactation strategy with the model(s) they are using. It is a repo-declared
contract, in the spirit of `AGENTS.md` / `ASSISTANT.md`, between a repository and
any coding agent (AI or human) that works on it.

It governs one thing: the lifecycle of evidence when context is limited, and
how a working view is sized to fit it. An agent captures raw records to a store
outside the context window, derives a compact projection sized for the active
model's budget and policy priorities, and restores verbatim bytes (or exact
byte ranges) from the store when a decision or report needs them. Provider-level
context summarization is an external context-state event, not an evidence
operation under this standard.

The active context is a cache. The record is the store. An agent must not
manage its own memory by rewriting strings in context and calling the result
evidence. A compact view or model-written summary is a derived artifact with
references, coverage, and declared losses, never a replacement for the bytes it
came from and never primary proof on its own.

Drop this file in a repository root (alongside `AGENTS.md` / `ASSISTANT.md`).
Agents that support the convention pick it up automatically. Modify only the
`## Repo-specific rules` section for your project. The protocol, operations,
and model-strategy rules below are the portable standard and must not be
weakened. You may add rules, never remove the core seven.

## Vocabulary

| Term | Meaning |
|------|---------|
| Record | One immutable unit of captured bytes stored in the store. |
| Primary evidence record | A record that is not derived (for example a log, test output, file snapshot, or command output). Can support a claim on its own. |
| Derived record | A model-written summary, note, or projection (`derived: true`, or kinds `summary`, `context_state`, `projection`). A context aid that can never be the sole primary support for a claim. |
| Store | An append-only, content-addressed collection of records and their ledger events. |
| Record ID | The SHA-256 hex digest of a record's exact bytes. Agents do not invent IDs. |
| Context-state event | A ledger event with `type: "context_state"` recording an external context event (such as provider compaction). Carries zero evidence bytes, is skipped by projection byte accounting, and cannot support a claim. |
| Projection | A compact, derived view of records with source references, byte spans, and excerpts. |
| Reference | A record ID plus its hash, role, and byte span in the processed record text. |
| Coverage | Byte identity `captured_bytes = referenced_bytes + declared_omitted_bytes`, plus the v0.1.0 three-way ID partition. |
| Loss declaration | A named policy, a reason, the affected record IDs, and the omitted source bytes. |
| Rehydration | Hash-verified retrieval of stored record bytes by ID, either the full object or an exact `[start, end)` byte range. |
| Claim | A statement in a decision or report that must cite at least one rehydrated primary evidence record. |

## The protocol

When asked to compact, summarize, or manage context mid-task, or when a repo
declares this file and the work is non-trivial, the agent MUST:

1. **Capture before compacting.** Capture every source that may inform a later
   decision or report as an immutable, content-addressed record before any
   projection is derived or before raw tool output is dropped from active
   context. Capturing tool output via stdin at execution time is encouraged so
   bulky output never has to linger in context. The store is append-only: no
   compactation operation deletes, overwrites, or rewrites captured bytes. A
   record ID is derived from its bytes, never chosen by the agent.
2. **Project, do not rewrite.** Treat active context as a cache. Derive a
   projection with source references, a coverage map, and a loss declaration,
   sized for the active model's declared budget. Never promote a self-written
   summary to the status of primary evidence; label derived notes as derived,
   and capture them with `--derived` or `--kind summary` if stored. If a fact
   matters, it carries the ID of the primary record it came from.
3. **No silent loss.** Every exclusion is attributable to a declared policy
   (`drop_kinds`, `dedupe`, `bounds`, `total_bounds`, `redaction`, `decode`, or
   `integrity`), with a reason and the affected record IDs. Anything a declared
   policy does not omit is retained subject to the projection's declared budget;
   unclassifiable items are never silently discarded without an omission entry.
   The projection states what was omitted and why and keeps byte coverage
   balanced.
4. **Rehydrate before deciding or reporting.** Before a bug fix, a gate
   decision, a model switch, or a final report, restore referenced primary
   records verbatim from the store by ID (whole record or an exact byte range)
   and read the restored bytes. Citations prove provenance, not entailment: the
   agent must check that the bytes support the statement. A claim backed only by
   a summary, a derived record, or an uncited assertion is UNVERIFIED, not a
   finding or conclusion.
5. **Verify before use.** Run `verify` (with `--expect-model` matching the active
   model) before relying on a projection. On mismatch, do not use the
   projection: re-derive it from the store with `project` and record an
   integrity incident in the report or ledger notes. Never hand-edit a
   projection to force a pass, and never call an unrepaired failure
   "re-derived".
6. **Budget and exit explicitly.** Size the projection against a declared
   `context_budget` and policy budget using a named token estimator and the
   active model. Track `exit_reason` on each projection: `green` (integrity,
   references, and coverage pass and no budget truncation occurred), `budget`
   (integrity passes and records were shortened by `bounds` or skipped by
   `total_bounds` to fit the declared budget), or `stall` (integrity, reference,
   or coverage failure). `budget` is a declared strategy outcome, not
   corruption. Never use a `stall` projection: re-derive once from the store,
   and escalate to the human if the same stall failure occurs twice with no
   change in state. Fixed retry counts are not a substitute for these exits.
7. **Report with provenance and honesty.** The final report includes
   ledger-derived provenance (record IDs, hashes, byte counts, what was
   rehydrated), the token estimate with its estimator named, what was omitted
   and why, the claims with their citations and UNVERIFIED status, and the
   validation status of any performance claim. Savings are reported as
   estimates, never as measured guarantees unless a controlled measurement
   exists.

## Operations contract

An implementation, whether a tool or a runtime, MUST provide these operations
with these meanings. It may add operations, not weaken these. The reference CLI
also provides `context` and `estimate` as standard additional commands.

| Operation | Required behavior |
|-----------|-------------------|
| `init` | Create the store structure. Refuse to destroy an existing store. |
| `capture` | Read bytes (`--file` or stdin `-`), compute the content hash, store verbatim bytes atomically, and append an immutable ledger event (`hash`, `bytes`, `kind`, `model`, `derived`, metadata). Idempotent for identical bytes already in the ledger. Mark derived kinds (`summary`, `context_state`, `projection`) or `--derived` captures with `derived: true`. Refuse common secret patterns in data or metadata unless `--allow-secrets` with a non-empty `--reason`; redact every metadata field that overlaps a secret-pattern match on the joined metadata (including matches spanning adjacent fields) or matches individually, leaving fields outside any match such as a clean `reason` intact. |
| `context` | Append a `context_state` ledger event (`bytes: 0`, `derived: true`, `type: "context_state"`, event label, model, note) after secret scanning. Never stored as a claim-supporting object. |
| `project` | Validate a declared policy, apply it deterministically to store records, and write a projection with `id = sha256(canonical_json(core))`, references, excerpts, coverage, omissions, redactions, named estimator, `context_budget`, and `budget_enforced: false`. Fail closed (exit `stall`, non-zero policy exit) on unresolved references or unbalanced coverage. Under `0.1.0` policies: size the unpinned byte budget from `max_tokens_total * bytes_per_token`, else `context_budget * context_fraction` tokens converted to bytes, else 5000 tokens (with optional `max_chars_total` byte cap); order pinned `keep_ids` first, then unpinned records by `priority_kinds` and `recent_first` within priority tier; keep pinned records whole (skipping `drop_kinds`, whole-record dedupe, line dedupe, and budget caps) while still applying `redact`; truncate unpinned records using `bounds_strategy` (`tail` or `head`) with honest byte offsets; and emit disjoint `id_accounting` sets. |
| `retrieve` | Restore exact bytes by ID only after verifying the stored object's SHA-256 and length integrity (`get_object`). With optional `--start-byte` and `--end-byte`, return the exact `[start, end)` byte slice after full-object verification. Never write inside the store root. |
| `verify` | Recheck projection ID hash, re-derive `core` from stored bytes and recorded `policy_object` and compare canonical equality (so hand-edited projections fail), recompute object and excerpt hashes, check coverage arithmetic, check no unresolved references, check `model` is declared and non-`unspecified`, check `--expect-model` when supplied, and check `id_accounting` partition completeness and disjointness when present. Emit a structured JSON verdict and non-zero exit on failure. Legacy `0.0.1`/`0.0.2` policies re-derive with legacy semantics. |
| `report` | Verify the projection first (including `expect_model` when given) and refuse to write a report on verification failure. Validate claims against primary records in the **store** (not restricted to projection excerpts, so omitted records remain citable). Rehydrate and hash-verify cited records; mark claims with no valid primary citation (including derived-only or context-state citations, missing records, or invalid byte ranges) `UNVERIFIED` and exit `2` while still writing the report. Find `redact` match spans on the full decoded record first, then render cited byte ranges (`byte_ranges` or first 8192 bytes with explicit range labels) replacing every overlapping match span with `[REDACTED]`, labeling redacted display and never calling partial or redacted output verbatim (so a slice through a secret cannot leak an unmatched fragment). Emit the canonical output fields below and exit `0` when every claim has primary support. |
| `ledger` | Show the append-only event sequence, including `context_state` events. Earlier entries must remain a prefix of later ones under tool operations. |

Policy and claim input formats for the reference CLI are specified in
`skills/compactation/SKILL.md` (fields table and JSON examples). Claims are a JSON
list of `{"claim": string, "record_ids": [ids...], "byte_ranges"?: {id: [start, end]}}`.

## Model strategy

This standard assists the agent with the model or models it is actually using.
It does not assume a single model or a stable context window.

- Declare the active model family, context budget, and estimator in every
  projection core as `model`, `context_budget`, and `estimator`. Do not leave
  `model` at `unspecified`: `verify` fails undeclared models. Pass
  `--expect-model <active-model>` to `verify` and `report` so cross-model reuse
  fails closed.
- `context_budget` may be a token count integer, a numeric string, or a `k`/`m`
  suffix string such as `"200k"`. Under `0.1.0` policies it drives projection
  sizing through `context_fraction` unless `max_tokens_total` is set. Set
  `budget_enforced` to true only when an external runtime actually enforces the
  budget (the reference CLI always emits `false`).
- Record provider compaction and similar runtime context-window events with
  `context` as context-state ledger events, not as evidence operations. The
  evidence store survives them unchanged; re-derive projections from the store
  afterward and re-verify.
- On a model switch, re-derive projections for the new model's budget with
  `--model <new-model>` and verify with `--expect-model <new-model>`. Do not
  assume a summary or budget written for model A is faithful for B.
- Prefer a verification pass by a different model family where available; if
  unavailable, record the same-family limitation in the report.
- If the runtime cannot enforce a budget, keep it labeled advisory and reduce
  the autonomy claimed for the run.

## Performance expectation

Early work suggests an expected improvement of roughly **37 percent** in
session-management success relative to an unmanaged baseline. This is an
expectation from an initial trial with no control group, not a measured result.
It is **UNVALIDATED** and requires more data. Do not present it as proven, do not
use it to justify skipping verification, and do not drop evidence to chase the
number. The experiment that would validate or refute it is specified in
`docs/VALIDATION.md`.

## Output format

A compaction record and a report use this shape. Keep the field names stable.
`Coverage` byte figures count captured source bytes; `Records` byte counts are
projected excerpt byte lengths; `span` offsets in JSON projections index the
processed (decoded, redacted, line-deduplicated) record text. `Integrity` is
`verified` in rendered reports because `report` refuses to render unverified
projections.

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

## Runtime boundary

`COMPACTATION.md` and its installed skill instruct the current agent. They are
not a store by themselves, a scheduler, a budget enforcer, or a kill switch. An
external runtime or tool must supply any claimed capability among:

- Durable, append-only storage across processes and restarts (the reference CLI
  supplies this on the local filesystem; without a tool or disk writes,
  context-only memory does not survive provider compaction).
- Content hashing and atomic writes.
- Deterministic projection and redaction policy enforcement. External-file
  writers must canonicalize output paths and refuse targets inside the store
  root so a projection, retrieved slice, or report can never replace captured
  evidence.
- Enforced token, time, or cost budgets during model inference.
- Isolated verifier contexts and execution logs.
- A documented pause or kill switch.

If a mechanism is missing, disclose it and reduce the autonomy claimed. An
advisory budget is not an enforced budget. The reference implementation in
`tools/compactation.py` (also bundled in the skill directory) supplies storage,
hashing, strategy projections, retrieval, verification, and reporting; runtime
budget enforcement, triggers, and kill switches remain runtime concerns. The
store has no external notarization anchor, so an attacker with raw filesystem
write access can rewrite ledger history coherently; keep stores out of git and
protect store directories with filesystem permissions.

## Repo-specific rules

<!-- Edit everything below this line for your project. -->

This is the canonical repository: an open-source standard, an installable
skill, a reference CLI, and a static site. Every adopter MUST fill this section
with checkable rules derived from their own code, tests, and docs.

- Priority invariants that must never regress: the seven protocol rules, the
  operations contract, the model-strategy rules, content-addressed IDs, the
  append-only ledger, the quickstart curl command, and the UNVALIDATED status
  of the 37 percent expectation.
- Known weak spots that always get a second pass: the output-format example
  (byte-identical across `COMPACTATION.md`, `SKILL.md`, and `default-protocol.md`),
  the coverage and `id_accounting` arithmetic, redaction patterns and report
  display redaction (a missed secret is a real leak), bundled CLI parity with
  `tools/compactation.py`, and any claim on the site that could be read as a
  measured performance guarantee.
- Extra lenses: `provenance` lens - every user-facing factual claim must map to
  `COMPACTATION.md`, `docs/TRACEABILITY.md`, or `docs/VALIDATION.md`; `web`
  lens - HTML parses, meta/OG tags match the site claims, and no em-dashes
  appear in user-facing copy; `tool` lens - `python3 -m unittest discover -s tests`
  passes and the demo reproduces capture, project, retrieve, and report.
- Review roles: R = `reviewer` subagent, C = `challenger` subagent under
  `ADVERSARIAL_REVIEW.md`; available model families are recorded in the report.
  Escalation authority: the NCO of record named in `README.md`.
- Commands the reviewer must run before reporting: execute the quickstart curl
  command and confirm the fetched file parses; run the unit tests; run
  `python3 tools/compactation.py --help`; confirm `index.html` and
  `public/index.html` are byte-identical; for site changes, run
  `npx wrangler deploy --dry-run` (never a live deploy during review).
