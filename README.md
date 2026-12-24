# compactation.dev

Compactation is a written standard, installable agent skill, and small Python
CLI for coding agents that need to shrink their working context. The agent may
drop detail from context, but it saves the original bytes first, declares what
it dropped, and re-checks consequential claims against those bytes before
asserting them.

- [COMPACTATION.md](./COMPACTATION.md) - the agent-readable contract you copy into your repo
- [skills/compactation/SKILL.md](./skills/compactation/SKILL.md) - the installable skill
- [tools/compactation.py](./tools/compactation.py) - the dependency-free reference CLI
- [index.html](./index.html) - the landing page source (Cloudflare Workers Assets)

License: MITNCOAI-1.0 (`LicenseRef-MITNCOAI-1.0`, see [LICENSE](./LICENSE)).
Copies and derivatives must keep the license notices and Section 2 exclusion
(including its restrictions on Excluded Parties).

## Terms used here

- **Compactation**: reducing an agent's active context while keeping an evidence record of what was removed.
- **Store / ledger**: the local content-addressed store and append-only event log written by the reference CLI (`.compactation/` by default).
- **Projection**: the reduced working view produced from captured records under a named policy. It is a derived view, not evidence itself.
- **Derived record**: a summary or note written by a model (`--derived` or kind `summary`/`projection`). It never backs a claim on its own.
- **Rehydrate**: pull hash-verified original bytes (or a specific byte range) back from the store instead of trusting a summary.

## Why this exists

On 2026-11-25 an agent compacted noisy logs mid-task, cut estimated tokens by
roughly 37 percent, discarded the originals, fixed the bug, and then tried to
write a full report from the compacted text. The saving was real; the evidence
chain was broken.

A lot of context advice stops at "take good notes." Notes are a model's
paraphrase rather than evidence, and naive shrinking often keeps the oldest
lines and cuts the error at the bottom of the log. COMPACTATION.md treats
compacting as a strategy you declare and verify:

- **Keep evidence out of the window, not out of reach.** Raw bytes live in an
  append-only store on disk keyed by SHA-256. Claims cite primary records from
  the store even when they were omitted from the compact projection.
- **Fit a budget on purpose.** Policies size unpinned projection bytes from
  `context_budget` and `context_fraction` (or `max_tokens_total`), prioritize
  `priority_kinds` and recent records, and keep the tail of logs (`bounds_strategy`).
  Pinned `keep_ids` are never budget-truncated (though secret redaction still applies).
- **Don't let summaries grade themselves.** Summaries, `--derived` notes, and
  context-state events cannot back a claim alone; unsupported claims become `UNVERIFIED`.
- **Rehydrate without refilling context.** `retrieve` verifies the whole object's
  hash and can return a byte range. `report` verifies the projection first and
  redacts matches on displayed text before slicing byte ranges.

The expectation is that agents using this standard will gain roughly **37
percent better-than-average session-management success** than an unmanaged
baseline. That number comes from an initial trial with no control group. It is
**UNVALIDATED** and requires more data. See [docs/VALIDATION.md](./docs/VALIDATION.md).
Never present it as a measured result, and never drop evidence to chase it.

## Prerequisites

- Python 3 (standard library only) for the CLI, tests, and demo.
- git to clone the repo, install the skill, and verify signed tags.
- Node.js/npm and a Cloudflare Workers account with Wrangler login only for `./deploy.sh`.

## What is in the repo

Read the standard and skill:

- [COMPACTATION.md](./COMPACTATION.md) - canonical contract and seven protocol rules
- [skills/compactation/SKILL.md](./skills/compactation/SKILL.md) - the installable skill
- [skills/compactation/default-protocol.md](./skills/compactation/default-protocol.md) - fallback protocol when a repo has no `COMPACTATION.md`
- [skills/compactation/default-policy.json](./skills/compactation/default-policy.json) - ready-to-run v0.1.0 policy bundled in the skill
- [skills/compactation/compactation.py](./skills/compactation/compactation.py) - CLI copy bundled in the skill (byte-identical to `tools/compactation.py`)

Use the tool and examples:

- [tools/compactation.py](./tools/compactation.py) - reference CLI
- [tests/](./tests/) - 75 unit tests for the CLI, skill parity, and contract consistency
- [examples/demo.py](./examples/demo.py) - reproducible noisy-log walkthrough
- [examples/noisy-log-policy.json](./examples/noisy-log-policy.json) - example policy

Project process and design:

- [docs/DESIGN.md](./docs/DESIGN.md) - design spec
- [docs/TRACEABILITY.md](./docs/TRACEABILITY.md) - rule-to-implementation matrix and review reconciliations
- [docs/BOUNDEDNESS-PROOF.md](./docs/BOUNDEDNESS-PROOF.md) - necessity proof for bounded operations, budgets, and paths
- [docs/VALIDATION.md](./docs/VALIDATION.md) - experiment plan for the 37 percent expectation
- [docs/DEPLOYMENT.md](./docs/DEPLOYMENT.md) - how the site is published
- [ADVERSARIAL_REVIEW.md](./ADVERSARIAL_REVIEW.md) - review standard applied to changes here
- [CONTRIBUTING.md](./CONTRIBUTING.md) - governance (issues first, signed commits, NCO signoff)
- [AGENTS.md](./AGENTS.md) - repo guide and invariants for coding agents working on this repo
- [CHANGELOG.md](./CHANGELOG.md) - version history and SHA-256 checksums
- [SECURITY.md](./SECURITY.md) - security and secret-handling policy
- [sbom.spdx.json](./sbom.spdx.json) - SPDX SBOM for the release

## Quickstart

```sh
curl -fsSL -O https://raw.githubusercontent.com/awdemos/compactation/v0.1.0/COMPACTATION.md
```

Place `COMPACTATION.md` at the repository root, next to `AGENTS.md` or
`README.md`. Keep every rule above the `## Repo-specific rules` heading intact
and fill that section with checkable rules derived from your own repo. The
quickstart pins to the signed `v0.1.0` tag; verify it with `git tag -v v0.1.0`.
Use the tag URL, not `main`, because branch content can move.

### Point your harness at it with AGENTS.md

Most harnesses auto-read `AGENTS.md` or `CLAUDE.md`, not `COMPACTATION.md` by
filename. Installing the skill covers skill-capable harnesses; for any other
harness (or to make the repo rule explicit), add this block to your repo's
`AGENTS.md` (and to `CLAUDE.md` or your tool's rules file if it uses one):

```markdown
## Evidence and context strategy

Follow `COMPACTATION.md` in this repository before compacting or summarizing
context, before a model switch, and before writing a report or claiming a bug
fix that depends on earlier tool output.

- Capture raw tool output or logs to the content-addressed store before dropping
  them from context. Keep `.compactation/` out of git.
- Project with a policy sized to the active model's context budget, then run
  `verify` with `--expect-model` before relying on the projection.
- Rehydrate primary records (or exact byte ranges) from the store and read them
  before fixes, gates, and reports. Summaries and derived notes never count as
  primary proof; mark claims without primary evidence UNVERIFIED.
- Never present the ~37 percent session-management expectation as measured: it
  is UNVALIDATED.
```

## Install the skill

```sh
git clone https://github.com/awdemos/compactation.git
cp -r compactation/skills/compactation ~/.claude/skills/
# or ~/.kimi-code/skills/ for Kimi Code
```

Copy the whole `compactation` directory into an existing skills directory. It
bundles `compactation.py`, `default-policy.json`, and `default-protocol.md`, so
the skill works even when the compactation repo is not cloned in your project.
In a repo that has `COMPACTATION.md`, that file's rules win.

Trigger phrases include **"compact this session"**, **"manage context with
compactation"**, or **"plan this with an evidence ledger"**. The skill tells the
agent to resolve paths from its own skill directory and pass its real model name.

## Use the reference tool

The CLI has no third-party dependencies and provides `init`, `capture`,
`context`, `project`, `verify`, `retrieve`, `ledger`, `report`, and `estimate`.

```sh
python3 tools/compactation.py --store .compactation init
pytest -q 2>&1 | python3 tools/compactation.py --store .compactation capture --kind test --model <active-model> --file -
python3 tools/compactation.py --store .compactation project \
  --policy skills/compactation/default-policy.json --model <active-model> --context-budget 200k --out projection.json
python3 tools/compactation.py --store .compactation verify --projection projection.json --expect-model <active-model>
python3 tools/compactation.py --store .compactation retrieve --id <record-id> --start-byte 1024 --end-byte 4096 --out slice.bin
python3 tools/compactation.py --store .compactation report \
  --projection projection.json --claims claims.json --expect-model <active-model> --out report.md
```

`claims.json` is a list of `{"claim": "...", "record_ids": ["<id>"], "byte_ranges": {"<id>": [start, end]}}`
entries (`byte_ranges` optional). v0.1.0 policies use
`"schema": "compactation/policy/0.1.0"`; the full field table is in
`skills/compactation/SKILL.md`. Legacy `0.0.1` and `0.0.2` policy schemas keep
their original derivation so older projections still verify.

This repo's `.gitignore` ignores `.compactation/`. Never commit captured stores
or reports containing sensitive data.

Run the tests and demo:

```sh
python3 -m unittest discover -s tests
python3 examples/demo.py
```

`package.json` wraps the same commands as `npm test`, `npm run demo`, and
`npm run deploy`. Token estimates use a named `utf8_bytes_over_<N>` heuristic
(default `utf8_bytes_over_4`), never a real tokenizer; savings percentages are
estimates and separate from the UNVALIDATED session-success expectation.

## Deploy the site

Before deploying a page that advertises a release tag, push and verify that
signed tag first and confirm the quickstart URL downloads (see
[docs/DEPLOYMENT.md](./docs/DEPLOYMENT.md)). Then run `./deploy.sh`.

`deploy.sh` runs `npm ci` when `node_modules` is missing, copies `index.html`
and `og-image.png` into `public/`, and runs `wrangler deploy`. Reviewers run
`npx wrangler deploy --dry-run` only. Live site: [compactation.dev](https://compactation.dev)
and `https://www.compactation.dev`.

## For AI agents reading this

If a repo contains `COMPACTATION.md`, its rules are binding. Read it before
compacting, before a model switch, and before writing a report that depends on
prior context. If no file is present but the user asks for compactation, use
`skills/compactation/SKILL.md` and its bundled `default-protocol.md`. Capture
first, size the projection to the active model's budget, verify with
`--expect-model`, rehydrate primary bytes before claiming, and mark the 37
percent expectation UNVALIDATED.

## Provenance

Every release is tagged and signed. Verify one with:

```sh
git tag -v v0.1.0
```

SHA-256 checksums for tracked release files are in `CHANGELOG.md`, and a
machine-readable SPDX SBOM is in `sbom.spdx.json`. Pre-1.0 semantic versioning
applies: behavior changes to operations or policy semantics bump the minor
version, and legacy policy schemas keep their original derivation.

## Governance

NCO of record: Andrew White. Contributions require an issue opened first,
cryptographically verified commits, and NCO signoff on every merge to `main`.
No tokens, keys, or credentials belong in this repository, its fixtures, or its
issues. This repository has been authored and reviewed under solo-maintainer
operation so far; independent NCO signoff on merges has not yet been observed,
and that limitation is recorded in `docs/TRACEABILITY.md` rather than presented
as a completed control.

## Version

0.1.0: strategy release. Budget-sized projections from `context_budget` and
policy priorities with tail bounds, pinned `keep_ids` semantics, and disjoint
`id_accounting`. `report` verifies first, cites primary records across the store,
blocks derived-only claims, and masks redaction matches before slicing display
ranges. Adds bounded `retrieve` slices, `context` events, `--expect-model` checks,
and bundled skill CLI/policy files. Rewrites the skill around the compactation
loop and aligns license text with MITNCOAI-1.0. Legacy policy derivation kept.

0.0.2: follow-up release adding `docs/BOUNDEDNESS-PROOF.md`, v0.0.2 version
alignment, legacy-policy compatibility, and expanded compatibility tests.

0.0.1: first public release of the corrected standard, installable skill,
reference CLI, test suite, validation plan, and static site.
