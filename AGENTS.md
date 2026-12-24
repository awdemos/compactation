# AGENTS.md - Compactation repository guide

License: MITNCOAI-1.0 (`LicenseRef-MITNCOAI-1.0`, see `LICENSE`). Copies and
derivatives of files here must keep the license notices and Section 2 exclusion
flow-down terms. `ADVERSARIAL_REVIEW.md` carries its own upstream MIT template
header on purpose; do not rewrite that header.

This file is for coding agents working **on** this repository. If you want to
adopt the standard **in another repo**, copy `COMPACTATION.md` there and add the
adopter `AGENTS.md` snippet from `README.md`.

## Read first

- `COMPACTATION.md` - the binding protocol, operations contract, model strategy, and repo-specific review rules. Read it before non-trivial work.
- `ADVERSARIAL_REVIEW.md` - review loop and lenses for non-trivial changes. Reviewers use `--dry-run` only and never run a live deploy.
- `CONTRIBUTING.md` - governance: issue opened before work/PRs, cryptographically signed commits, NCO signoff policy. Current NCO of record: Andrew White (`README.md`).
- `docs/DESIGN.md`, `docs/TRACEABILITY.md`, `docs/BOUNDEDNESS-PROOF.md`, `docs/VALIDATION.md`, `docs/DEPLOYMENT.md`.

## What lives where

- `COMPACTATION.md`: canonical standard dropped into adopting repos.
- `tools/compactation.py`: stdlib-only reference CLI.
- `skills/compactation/SKILL.md`: installable skill instructions and policy/claims schemas.
- `skills/compactation/compactation.py`: bundled CLI copy (must equal `tools/compactation.py` byte for byte).
- `skills/compactation/default-policy.json`: bundled `compactation/policy/0.1.0` policy.
- `skills/compactation/default-protocol.md`: fallback protocol when an adopting repo has no `COMPACTATION.md`.
- `skills/compactation/references/operations.md`: full command walkthrough, policy schema table, and examples for the skill workflow. Loaded on demand via skill_view, not auto-loaded; keep its content consistent with `SKILL.md` and the CLI's actual flags.
- `index.html` and `public/index.html`: static landing page and deployed copy. Keep byte-identical.
- `tests/test_compactation.py`: unittest suite (also asserts the parity and template sync rules above).
- `tools/make_release_metadata.py`: generates `CHANGELOG.md` checksum block and `sbom.spdx.json` for a release.
- `CHANGELOG.md`, `sbom.spdx.json`: release checksums and SPDX SBOM. Treat them as describing their release tag.

## Non-negotiable invariants

- Record IDs are `sha256(bytes)`. No CLI operation edits or deletes stored objects or rewrites earlier ledger entries. External `--out` paths must be outside the store (`guard_output_path`).
- Coverage balances: `captured_bytes = referenced_bytes + declared_omitted_bytes`. Under `compactation/policy/0.1.0`, `id_accounting` is a disjoint three-set partition of captured record IDs.
- Derived records (`derived: true` or kinds `summary`, `context_state`, `projection`) and `context_state` events never serve as primary support for a claim. Claims cite primary records in the **store**, not just records present in the projection.
- `report` verifies the projection (including `expect_model` when passed) and refuses to write on failure. It finds policy `redact` match spans on the full decoded record before slicing display ranges, replacing overlaps with `[REDACTED]`. Report exit codes: `0` all claims cited, `2` some UNVERIFIED (report still written), `1` verification/integrity failure, `4` bad input.
- `verify` rejects undeclared (`unspecified` or empty) models and supports `--expect-model`. `retrieve` hash-verifies the whole object before returning any bytes or slice. CLI always emits `budget_enforced: false` (runtime budgets are external).
- Redaction pattern safety (`safe_redact_pattern`, pattern length/count limits, non-expanding replacements) and secret capture refusal (unless `--allow-secrets` with `--reason`) must not be weakened. Metadata redaction uses joined-string match spans (`redact_joined_metadata`) so cross-field matches are redacted and clean fields outside a match survive.
- Legacy policy schemas `compactation/policy/0.0.1` and `0.0.2` keep deriving via `_derive_core_legacy` so projections created by older releases still verify. Do not point them at `_derive_core_strategy`.
- The ~37 percent session-management figure is **UNVALIDATED** everywhere it appears. Never state it as measured. Distinguish governance policy from observed independent NCO signoff; do not claim independent signoffs that have not happened.
- No em-dashes (U+2014) in user-facing copy or docs. Site and README copy should sound like a person wrote it: direct sentences, no bureaucratic filler.

## Files that must stay in sync

1. After editing `tools/compactation.py`, copy it: `cp tools/compactation.py skills/compactation/compactation.py`.
2. The fenced `markdown` output block starting `## Compactation - <scope>` is byte-identical in `COMPACTATION.md`, `SKILL.md`, and `default-protocol.md`. Field names and literals (such as `Integrity: verified` and `Validation status: unvalidated (see docs/VALIDATION.md)`) match what `cmd_report` emits.
3. After editing `index.html`, run `cp index.html public/index.html`.
4. If policy semantics or operations behavior changes, bump the minor version (pre-1.0 semver). Keep policy schema `compactation/policy/0.1.0` unless the policy format itself changes, and preserve legacy policy derivation.

## Commands to run before reporting done

```sh
python3 -m unittest discover -s tests
python3 examples/demo.py
python3 tools/compactation.py --help
python3 -c "from html.parser import HTMLParser; HTMLParser().feed(open('index.html').read())"
diff index.html public/index.html
! grep -rP '\x{2014}' index.html public/index.html README.md
npx wrangler deploy --dry-run
```

Note: the unit tests and `project`/`verify` use temporary directories and write
nothing to `.compactation/`. Never commit a `.compactation/` store, `node_modules/`,
or `.wrangler/` state. Do not run a live deploy from a review pass.

## Release procedure (gate order matters)

Published tags are immutable. Never move, delete, or force-push a published tag
and never force-push `main`. If `origin/main` moved, rebase onto it first.

1. Choose version: patch for compatible tightening/docs/examples; minor for behavior changes to operations or policy. Keep version references consistent across:
   - `tools/compactation.py` (`VERSION`, and `SCHEMA` / `CURRENT_POLICY_SCHEMA` only if their formats change)
   - `package.json` and `package-lock.json` (top-level `version` and `packages[""].version`)
   - `tools/make_release_metadata.py` (`VERSION`, `RELEASE_DATE`, `RELEASE_NOTES`)
   - `index.html` (`softwareVersion`, hero eyebrow, quickstart curl tag, `git tag -v` commands, footer version)
   - `README.md` (quickstart curl, `git tag -v`, test count, Version section)
   - Test counts on `index.html` and `README.md` must equal the real `unittest` count.
2. Run the full command list above, then `cp index.html public/index.html` and run `python3 tools/make_release_metadata.py`. The generator only covers the new release version's checksum block and preserves earlier release sections. Verify checksums against committed blobs after committing.
3. Commit with `git commit -S` (signed) referencing an opened issue. Push commits to `main`, then create and push a signed tag:
   ```sh
   git tag -s vX.Y.Z -m "vX.Y.Z: <summary>"
   git push origin vX.Y.Z
   git tag -v vX.Y.Z
   git ls-remote --tags origin vX.Y.Z
   ```
4. **Before** deploying the site, confirm the quickstart URL from the tag downloads and matches local `COMPACTATION.md`:
   ```sh
   curl -fsSL -O https://raw.githubusercontent.com/awdemos/compactation/vX.Y.Z/COMPACTATION.md
   sha256sum COMPACTATION.md
   ```
5. Deploy with `./deploy.sh` and verify both `https://compactation.dev/` and `https://www.compactation.dev/` return the same SHA-256 as `public/index.html` (check plain URLs and cache-busting query URLs; Cloudflare edge cache can briefly serve the previous asset).

## Post-release docs-only changes

Do not re-run `make_release_metadata.py` for post-release doc edits when the tool
version stays the same: that would rewrite an already-tagged release's checksum
block with hashes from commits the tag does not point to. Instead leave the
released checksum section and SBOM alone and add notes under `## [Unreleased]`
in `CHANGELOG.md` until the next release is cut.
