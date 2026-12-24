---
name: compactation
description: Use when compacting or summarizing context mid-task, when a session nears a context budget, when large tool outputs or logs crowd active context, before a model switch or after provider compaction, or when a repository contains COMPACTATION.md. Keeps raw evidence on disk in a content-addressed store, builds a model-budget-aware working projection, and retrieves exact bytes before making consequential claims.
version: 0.1.0
author: Andrew White (@awdemos), Hermes Agent
license: MITNCOAI-1.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [context-management, compaction, evidence, provenance, verification]
    category: software-development
    upstream:
      repo: awdemos/compactation
      path: skills/compactation
---

# Compactation

License: MITNCOAI-1.0 (LicenseRef-MITNCOAI-1.0), under the same repository
`LICENSE` terms (notices and Section 2 exclusion flow down to copies and
derivatives).

## What this gives you

Compactation strategy is deciding what stays in the model's context window, what
gets left out, and how you get exact bytes back when a decision depends on them.
This skill does three things to make that work:

1. **Gets raw bytes out of context without losing them.** Tool output, logs, and
   test runs go into an on-disk store keyed by SHA-256 before you summarize them.
   Your context only holds a small projection plus record IDs.
2. **Sizes the projection to the model you are actually using.** `project` takes
   the model name and context budget, spends a declared fraction of that budget on
   evidence, prefers kinds you mark as high priority, favors recent records over
   stale noise, and truncates from the head of a log (keeping the tail, where
   errors usually live).
3. **Pulls exact bytes back on demand.** `retrieve` restores a whole record or a
   specific byte range after verifying its hash, so rehydrating proof for one
   claim does not refill your context with the whole log.

The skill instructs you, the current agent. It is not a runtime budget enforcer,
a scheduler, or a kill switch. `budget_enforced` is always `false` from the CLI:
budget limits on a projection are enforced by `project`, but enforcing a model's
context window during inference is the runtime's job.

## Setup and paths

Resolve `<SKILL_DIR>` to the directory containing this `SKILL.md`. This skill
bundles:

- `<SKILL_DIR>/compactation.py`: dependency-free stdlib Python CLI (identical to
  `tools/compactation.py` in the compactation repo).
- `<SKILL_DIR>/default-policy.json`: a ready-to-run `0.1.0` policy.
- `<SKILL_DIR>/default-protocol.md`: standalone protocol used only when the repo
  has no `COMPACTATION.md`.
- `<SKILL_DIR>/references/operations.md`: full command walkthrough, policy
  schema table, pressure tiers, and claims examples (load on demand).

Use `python3 <SKILL_DIR>/compactation.py` unless the repo has its own copy of
`tools/compactation.py` from this release. Never assume a target repo contains
`tools/` or `examples/`.

Keep the store in `.compactation` at the repo root (pass `--store .compactation`
or set `COMPACTATION_STORE`). Confirm `.compactation/` is gitignored before
committing, and never commit captured logs or reports that might hold sensitive
data. All `--out` paths must be outside the store; the CLI refuses store-internal
targets.

If the repo contains `COMPACTATION.md`, read it first: its rules bind you. It may
add stricter rules but cannot remove the core seven. If it has no
`COMPACTATION.md`, use the bundled `default-protocol.md` alongside this skill.

## Compactation workflow

Full invocations, the policy schema table, pressure tiers, and claims examples
live in [`references/operations.md`](references/operations.md); load it before
the first capture in a session. The discipline in short:

1. **Capture as you go, before compacting.** Pipe large tool output straight
   into the store (`init`, then `capture --kind <kind> --model <active-model>`)
   when evidence enters the session, never after context pressure hits. Capture
   raw records before writing your own working summary. Derived records
   (`summary`, `context_state`, `projection`, or `--derived`) are context aids
   and can never serve as primary claim support.
2. **Choose a policy sized for the model and pressure.** Copy
   `default-policy.json` to a work path outside the store and adjust it (schema
   table and pressure tiers in `references/operations.md`). Never leave
   `--model` at its default `unspecified`: `verify` rejects undeclared models.
3. **Project and verify before dropping raw text from context.** `project`,
   then `verify --expect-model <active-model>`. Only after `verify` passes may
   you drop raw outputs and rely on the projection plus retrieval. Read
   `exit_reason`: `green` (integrity passes, no budget truncation); `budget`
   (integrity passes, records shortened or skipped to fit the declared budget;
   a normal outcome, not corruption); `stall` (unresolved reference, hash or
   byte failure, or coverage imbalance; do not use for decisions, re-derive
   once, and stop plus escalate to the human on a second identical failure).
4. **Log context-window events.** Provider compaction or runtime truncation is
   recorded with `context --event provider_compaction` as context state, which
   is skipped by budget accounting and cannot back a claim.
5. **Rehydrate exact bytes before deciding or reporting.** `retrieve --id`
   (optionally `--start-byte`/`--end-byte`) hash-verifies the whole stored
   object before returning any bytes. Citing an ID proves where bytes came
   from, not that they support the claim: read them.
6. **Report with claims JSON.** `claims.json` is a list of
   `{claim, record_ids, byte_ranges?}` objects; a claim may cite any primary
   record in the store, including ones omitted from the projection. `report`
   verifies the projection first, marks claims without a primary record
   `UNVERIFIED`, and exits 0 (all cited), 2 (some unverified, report still
   written), or 1 (integrity failure, no report).

## Protocol

Seven rules, each with a Why and a Proof obligation that output must satisfy.

### 1. Capture before compacting

Capture raw evidence as immutable, content-addressed records before deriving
any compact view. Record IDs are SHA-256 of exact bytes.

Why: compacting noisy logs and discarding originals is how an agent loses the
exact line that proves a diagnosis.

Proof obligation: for every captured source, `record(id, bytes)` satisfies
`id = sha256(bytes)`. `project` and `retrieve` never modify stored objects or
rewrite earlier ledger entries, and earlier captured records remain in the
ledger.

### 2. Project, do not rewrite

Derive a compact projection from the store under a named policy. Active context
and model-written summaries are derived views, never primary evidence.

Why: a summary is a hypothesis about the evidence. Treating it as authoritative
is how a wrong fix gets a confident report.

Proof obligation: every `core.records` entry has `id` present in the store with
`sha256(raw) = hash` and `sha256(excerpt) = excerpt_hash`. Derived records
(`derived: true` or kinds `summary`, `context_state`, `projection`) are excluded
from primary claim support in `report`.

### 3. No silent loss

Every exclusion or byte reduction is attributed to a named policy with a reason,
affected IDs, and byte counts. Unclassifiable items are retained unless a
declared policy omits them.

Why: silent omission looks identical to evidence that never existed.

Proof obligation: `captured_bytes = referenced_bytes + declared_omitted_bytes`,
and each omission entry carries non-empty `policy` and `reason`, `ids`, and
`bytes`. Under `compactation/policy/0.1.0`, `core.id_accounting` partitions
captured record IDs into three pairwise disjoint sets
(`referenced_only_ids`, `partially_omitted_ids`, `fully_omitted_ids`) whose union
is all captured record IDs (a partially truncated record appears in
`partially_omitted_ids` and in an omission's affected IDs, which is expected).

### 4. Rehydrate before deciding or reporting

Restore referenced records from the store by ID (full bytes or an exact byte
range) before a fix, gate, model switch, or final report, and read them.

Why: a fix driven by a summary can miss the one line that mattered; a report
built from a summary cannot prove its claims.

Proof obligation: for every consequential claim in `report`, at least one cited
`id` resolves to a primary, non-derived record in the store whose `retrieve`
bytes pass SHA-256 verification. A claim without one is rendered `UNVERIFIED`
and `report` exits `2`. Fix and gate decisions carry the same obligation on the
agent: `retrieve` the cited IDs and inspect bytes before acting.

### 5. Verify before use

Run `verify` on a projection before relying on it. On failure, stop using the
projection and re-derive it from the store; never hand-edit a projection to make
it pass.

Why: a corrupted, stale, or wrong-model projection silently poisons later work.

Proof obligation: `verify(p, expect_model=m) = pass` implies projection ID
matches `sha256(canonical_json(core))`, core re-derives identically from store
bytes and `policy_object`, all object and excerpt hashes match, coverage
balances, no references are unresolved, `model` is declared (not `unspecified`),
`model = m` when `m` is given, and for `0.1.0` policies `id_accounting` is a
disjoint partition of captured IDs. Any failed check implies `pass = false`.

### 6. Budget and exit explicitly

Size projections against a declared `context_budget` and policy budget, with a
named estimator and model. Track `exit_reason` and stop loops on explicit exits.

Why: untracked budgets turn compaction into an unbounded rewrite, and fixed retry
counts cannot tell slow progress from a stuck loop.

Proof obligation: each projection core records `model`, `estimator`,
`context_budget`, `budget_enforced: false` (for the CLI), and `exit_reason` in
`{green, budget, stall}` with the meanings defined in step 3 above. Two
consecutive `stall` outcomes with the same unresolved cause and no state change
mean escalate to the human and stop autonomous retrying.

### 7. Report with provenance and honesty

Report the ledger-derived figures, model, estimator name, omissions, and
validation status. Label unsupported claims and unvalidated numbers plainly.

Why: a report without provenance cannot be checked, and estimates quoted as
measurements mislead operators.

Proof obligation: emitted reports include `Model`, `Estimator`, `Policy`,
`Status`, `Projection`, `Coverage`, `Records`, `Omitted`, `Redactions`,
`Token estimate`, `Rehydrated for decisions`, `Integrity: verified`,
`UNVERIFIED`, and `Validation status: unvalidated (see docs/VALIDATION.md)`.
Every performance figure from this workflow is an estimate. The ~37 percent
session-management expectation is **UNVALIDATED** and comes from an initial
trial with no control group (see `docs/VALIDATION.md` in the standard repo).
Never drop evidence to chase that number.

## When the Python tool is unavailable

Follow the protocol with ordinary disk files and hash tools, and reduce claimed
autonomy:

- Write raw evidence to plain files in an ignored directory (for example
  `.compactation-manual/`) before summarizing. Compute IDs with
  `sha256sum` (or `shasum -a 256`) and name files `<sha256>.bin`.
- Never delete those files during the session. Session-only memory does not
  survive provider compaction or restart, so files on disk are the minimum
  fallback; if you cannot even write to disk, do not compact evidence-dependent
  material and tell the user.
- Record omissions, policy names, byte counts, and `model` in a plain markdown
  ledger, and mark provenance as manual and unverified by CLI. Retrieve and
  re-hash files before consequential claims; without hash-verified retrieval,
  label claims `UNVERIFIED`.

## Model strategy and multi-model checks

- Record the real `model` in every projection and projection-producing command.
  `verify --expect-model` catches accidental reuse of a projection built for a
  different model. Re-project on model switch and re-verify references.
- Prefer a verifier from a different model family where one is available; if
  unavailable, record that limitation rather than implying independence.
- Secret capture refuses common secret patterns unless `--allow-secrets` and an
  explicit `--reason` are passed. Redaction policies do not remove secrets from
  stored objects, and secret detection is heuristic, not a proof of absence.

## Output format

Use this exact shape for compactation records. When `report` writes a file, it
emits these field names and fills them from the verified projection and cited
store records (`Records` byte counts are projected excerpt sizes):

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

## Common mistakes

- Compacting first and capturing later, or deleting originals after `project`.
- Citing your own summary (`--kind summary`) or a context-state note as proof.
- Refusing to cite a record just because it was omitted from the projection
  (citations come from the store; that is the point of compactation).
- Running `retrieve` on a multi-megabyte record without `--start-byte` /
  `--end-byte` and refilling context with noise.
- Rehydrating an ID and quoting it without reading whether it supports the claim.
- Passing `--model claude-...` or any literal model from an example instead of
  the model you actually run on.
- Treating `Status: budget` as corruption (it is a declared budget fit) or
  `Status: green` as proof that the projection contains every byte.
- Quoting the ~37 percent expectation as a measured result.
