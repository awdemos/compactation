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

### 1. Capture as you go, before compacting

Capture evidence when it enters the session, not after context pressure hits.
Pipe large tool output straight into the store so you do not have to keep raw
bytes in context to save them:

```sh
python3 <SKILL_DIR>/compactation.py --store .compactation init
pytest -q 2>&1 | python3 <SKILL_DIR>/compactation.py --store .compactation capture --kind test --model <active-model> --file - --note "pytest run"
python3 <SKILL_DIR>/compactation.py --store .compactation capture --file noisy.log --kind log --model <active-model>
```

- Use `<active-model>` for the model you are actually running (for example your
  real deployed model ID). Never copy a placeholder literally, and never leave
  `--model` at its default `unspecified`: `verify` rejects projections whose
  model is undeclared.
- `--kind` is a free-form label you use for policy matching (`log`, `test`,
  `error`, `diff`, `metric`, `decision`, etc.).
- Records of kind `summary`, `context_state`, or `projection`, or any capture
  with `--derived`, are tagged as **derived**. Derived records are context aids.
  They can never serve as primary evidence for a claim in `report`.
- Before you write a compact working summary of your own, capture the raw
  records first. You may then write a short derived note for your own working
  state, and optionally store it with `--kind summary --derived` so it is
  clearly labeled as derived.

### 2. Choose a policy sized for the model and pressure

Copy `<SKILL_DIR>/default-policy.json` to a work path outside the store (for
example `policy.json`) and adjust it for the task. Policy schema
`compactation/policy/0.1.0`:

| Field | Type (default) | Meaning |
|-------|----------------|---------|
| `schema` | string (required) | `"compactation/policy/0.1.0"`. Legacy `0.0.1`/`0.0.2` policies still run with legacy semantics. |
| `name` | string (`"unnamed"`) | Policy name recorded in the projection. |
| `keep_ids` | list of 64-hex IDs (`[]`) | Pinned records. Never dropped by `drop_kinds`, never deduped, and never cut by per-record or total budget. Secret redaction still applies and is declared. Use sparingly: pinned bytes sit outside the total token budget. |
| `drop_kinds` | list of strings (`[]`) | Record kinds omitted whole from the projection. |
| `priority_kinds` | list of strings (`[]`) | Unpinned records in these kinds are considered first, in this order. Unlisted kinds come after them. |
| `recent_first` | bool (`true`) | Within the same priority tier, newer captured records are considered before older ones. |
| `bounds_strategy` | `"tail"` or `"head"` (`"tail"`) | When truncating a record, keep the end (`tail`, good for logs) or the start (`head`, good for configs/structured files). |
| `context_fraction` | number in (0, 1] (`0.25`) | Fraction of a numeric `context_budget` spent on unpinned projected evidence. |
| `max_tokens_total` | positive int (optional) | Explicit total estimated-token budget for unpinned excerpts. Overrides the `context_budget * context_fraction` calculation; default fallback is 5000 tokens. |
| `bytes_per_token` | int in 1..16 (`4`) | Divisor for the named heuristic `utf8_bytes_over_<N>`. An estimate, never a tokenizer. |
| `max_chars_per_record` | positive int (`4000`) | Per-record character cap before budget slicing. |
| `max_chars_total` | positive int (optional) | Optional extra total byte cap, combined with the token budget by taking the smaller. Omit unless needed. |
| `dedupe` | bool (`true`) | Omit duplicate whole records (non-pinned) and collapse repeated identical non-blank lines inside records, declaring the bytes. |
| `redact` | list of `{pattern, replacement}` (`[]`, max 32) | Regex rules applied to projection excerpts and report display. Replacements must not be longer than matches; complex nested-quantifier regexes are rejected. Never edits stored bytes. |

Pressure tiers are just policy choices you make and declare:

- **Normal pressure:** default `context_fraction` (0.25), keep priority kinds
  broad, pin only a handful of critical records.
- **Tight pressure (near context limit):** lower `context_fraction` (for example
  0.10) or set a smaller `max_tokens_total`, trim `max_chars_per_record` (for
  example 1500), set `bounds_strategy: "tail"` for log-heavy tasks, and narrow
  `priority_kinds` to the kinds that matter for the next step (such as `error`,
  `test`, `diff`).
- **Model switch:** re-project for the new model's budget rather than reusing a
  projection sized for the old model.

### 3. Project and verify before dropping raw text from context

```sh
python3 <SKILL_DIR>/compactation.py --store .compactation project \
  --policy policy.json --out projection.json \
  --model <active-model> --context-budget <budget-tokens-or-200k>
python3 <SKILL_DIR>/compactation.py --store .compactation verify \
  --projection projection.json --expect-model <active-model>
```

Only after `verify` passes do you drop raw tool outputs from your active working
context and rely on the projection plus on-demand retrieval. Your in-context
working state (goal, decisions so far, open questions, next step, and pinned
record IDs) is a derived note: keep it short and never cite it as evidence.

Read `exit_reason` in the projection `core` and in `project`/`verify` output:

- `green`: hashes, references, and coverage all pass, and no budget truncation
  occurred. Policy exclusions (`drop_kinds`), dedupe, and redaction do not stop
  a projection from being `green`; they are declared in `omissions`.
- `budget`: integrity checks pass, and records were shortened (`bounds`) or
  skipped (`total_bounds`) to fit the declared budget. This is a normal compactation
  outcome, not corruption. If too much useful evidence was cut, tighten the
  policy's priorities or pin specific records and re-project.
- `stall`: a reference could not be resolved, an object failed hash or byte-count
  checks, or byte coverage failed to balance. Do not use the projection for
  decisions. Re-derive once with `project` from the store. If you hit the same
  failure a second time with no state change, stop and escalate to the human.

`context-budget` accepts an integer token count or a string like `"200k"` or
`"128k"`. Non-numeric budget strings are recorded as advisory labels and fall
back to `max_tokens_total` or 5000 tokens.

### 4. Log context-window events

When provider compaction or automatic runtime truncation happens, record it as
context state (not as an evidence record):

```sh
python3 <SKILL_DIR>/compactation.py --store .compactation context \
  --event provider_compaction --model <active-model> --note "runtime compacted context"
```

These events appear in `ledger` with `type: "context_state"`, are skipped by
`project` byte accounting, and cannot back a claim.

### 5. Rehydrate exact bytes before deciding or reporting

Before a bug fix, a gate decision, a model switch, or a final report, pull the
relevant original bytes back and read them:

```sh
python3 <SKILL_DIR>/compactation.py --store .compactation retrieve --id <record-id>
python3 <SKILL_DIR>/compactation.py --store .compactation retrieve \
  --id <record-id> --start-byte <start> --end-byte <end> --out evidence-slice.bin
```

Every `retrieve` hash-verifies the entire stored object before returning any
bytes. Use `--start-byte` and `--end-byte` (byte offsets, end exclusive) to pull
just the relevant span when a record is large.

Citing a record ID proves **where** bytes came from, not that they support your
claim. Read the retrieved bytes and check they actually support the statement.

### 6. Report with claims JSON

`claims.json` is a JSON list of objects:

```json
[
  {
    "claim": "The parser crashes on a null header at src/parse.rs:88",
    "record_ids": ["<64-hex-primary-record-id>"],
    "byte_ranges": {"<64-hex-primary-record-id>": [1024, 1180]}
  },
  {
    "claim": "Deployment latency also regressed",
    "record_ids": []
  }
]
```

- `claim` (string, required) and `record_ids` (list of strings, required) name the
  statement and supporting records. `byte_ranges` (optional object mapping a
  record ID to `[start, end]` byte offsets) selects exact spans to show.
- You may cite any primary record in the store, including a record omitted from
  the projection. Compactation is supposed to keep citable evidence out of active
  context.
- `report` verifies the projection first (including `--expect-model` when given)
  and refuses to render if verification fails. It hash-verifies every cited
  object and marks a claim `UNVERIFIED` if it cites no primary record (including
  claims that cite only summaries or context-state events).
- In the report's `Rehydrated evidence excerpts` section, `redact` matches are
  found on the full decoded record first, and each cited byte range is rendered
  with every overlapping match replaced by `[REDACTED]`. Slicing a range that
  cuts through a secret therefore cannot leak an unmatched fragment. Each block
  states its source byte range and whether display redaction was applied.
  These are labeled excerpts, never a claim of unredacted raw output. If display
  was redacted and you need to confirm a detail, read the stored bytes locally
  via `retrieve` rather than quoting them into public output.

```sh
python3 <SKILL_DIR>/compactation.py --store .compactation report \
  --projection projection.json --claims claims.json \
  --expect-model <active-model> --out report.md
```

`report` exits 0 when every claim cites at least one valid primary record, exits
`2` (`EXIT_POLICY`) when any claim is `UNVERIFIED` (the report is still written so
unverified claims stay visible), and exits `1` (`EXIT_INTEGRITY`) if projection
verification fails (refusing to write the report).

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
