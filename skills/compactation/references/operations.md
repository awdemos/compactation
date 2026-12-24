# Compactation operations walkthrough

Bundled with the compactation skill. Full command-level companion to the
`## Compactation workflow` section of `SKILL.md`: every invocation, the policy
schema table, pressure tiers, and the claims examples. Load this file before
the first capture in a session, or whenever a flag or schema field is unclear.
The binding discipline lives in `SKILL.md` (Protocol) and in the repo's
`COMPACTATION.md` when one is present; nothing here relaxes it.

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

