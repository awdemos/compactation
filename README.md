# compactation.dev

<!-- product-intro-video -->
<a href="https://github.com/awdemos/compactation/releases/download/intro-video/awdemos-compactation-intro.mp4?v=3"><img src="https://github.com/awdemos/compactation/releases/download/intro-video/awdemos-compactation-preview.gif?v=3" alt="Compactation intro video preview (click for full video with sound)" width="100%"></a>

<p align="center"><a href="https://github.com/awdemos/compactation/releases/download/intro-video/awdemos-compactation-intro.mp4?v=3">Watch or download the intro video with sound (MP4)</a> | <a href="https://github.com/awdemos/compactation/releases/download/intro-video/awdemos-compactation-poster.jpg?v=3">Poster image</a></p>
<!-- /product-intro-video -->


Compactation is a written standard for coding agents that shrink their working context. The agent may drop detail, but it saves the original bytes first, declares what it dropped, and re-checks any consequential claim against those bytes before using it. This repo holds the standard, an installable agent skill, a dependency-free Python reference CLI, and the static site at [compactation.dev](https://compactation.dev).

## Terms used here

- **Compactation**: reducing an agent's active context while keeping an evidence record of what was removed.
- **Ledger**: the local store of captured evidence that the reference CLI writes to.
- **Projection**: the reduced, model-facing summary produced from captured evidence under a named policy.
- **Rehydrate**: read the original bytes back out of the ledger instead of trusting the summary.

## What is in the repo

Read the standard:

- [COMPACTATION.md](./COMPACTATION.md) - the canonical agent-readable contract you copy into your repo, including the seven protocol rules
- [skill/compactation/SKILL.md](./skill/compactation/SKILL.md) - the installable skill
- [skill/compactation/default-protocol.md](./skill/compactation/default-protocol.md) - the fallback protocol used when a repo has no `COMPACTATION.md`

Use the tool:

- [tools/compactation.py](./tools/compactation.py) - reference CLI for capture, projection, verification, retrieval, and reporting
- [tests/](./tests/) - 52 unit tests for the reference CLI
- [examples/demo.py](./examples/demo.py) - reproducible noisy-log walkthrough
- [examples/noisy-log-policy.json](./examples/noisy-log-policy.json) - example projection policy

Project process and design:

- [docs/DESIGN.md](./docs/DESIGN.md) - design spec behind the standard
- [docs/TRACEABILITY.md](./docs/TRACEABILITY.md) - rule-to-implementation matrix
- [docs/BOUNDEDNESS-PROOF.md](./docs/BOUNDEDNESS-PROOF.md) - why bounded authority, budgets, and paths matter for correctness
- [docs/VALIDATION.md](./docs/VALIDATION.md) - experiment plan for the performance expectation
- [docs/DEPLOYMENT.md](./docs/DEPLOYMENT.md) - how the site is published
- [ADVERSARIAL_REVIEW.md](./ADVERSARIAL_REVIEW.md) - review standard applied to changes here
- [CONTRIBUTING.md](./CONTRIBUTING.md) - governance
- [CHANGELOG.md](./CHANGELOG.md) - version history and SHA-256 checksums
- [SECURITY.md](./SECURITY.md) - vulnerability and secret-handling policy
- [index.html](./index.html) - landing page source

## Prerequisites

- Python 3 for the CLI, the tests, and the demo.
- git to clone the repo and install the skill.
- Node.js and npm, plus a Cloudflare Workers account with `wrangler` credentials, for `./deploy.sh`.

## Why this exists

On 2026-11-25 an agent compacted noisy logs mid-task, cut estimated tokens by roughly 37 percent, discarded the originals, fixed the bug, and then tried to write a full report from the compacted text. The saving was real and the evidence chain was gone. Compactation exists so the saving and the evidence chain can both survive.

## Quickstart

```sh
curl -fsSL -O https://raw.githubusercontent.com/awdemos/compactation/v0.0.2/COMPACTATION.md
```

Place `COMPACTATION.md` at the repository root, next to `AGENTS.md` or `README.md`. Keep every rule above the `## Repo-specific rules` heading intact and fill that section with checkable rules derived from your own repo. The quickstart pins to the `v0.0.2` tag rather than `main`, because branch content can move.

## Install the skill

```sh
git clone https://github.com/awdemos/compactation.git
cp -r compactation/skill/compactation <your-agent-skills-directory>/
```

Copy the `compactation` directory into the skills directory your agent already uses. Two known examples are `~/.claude/skills/` and `~/.kimi-code/skills/`; the directory has to exist on your machine first.

Then say **"compact this session"**, **"manage context with compactation"**, or **"plan this with an evidence ledger"**. The skill looks for your repo's `COMPACTATION.md` and follows it. Without one it uses the bundled `default-protocol.md`.

## Use the reference tool

The CLI has no third-party dependencies. `--store` points at a local directory that holds captured evidence.

```sh
python3 tools/compactation.py --store .compactation init
python3 tools/compactation.py --store .compactation capture --file noisy.log --kind log --model <model-name>
python3 tools/compactation.py --store .compactation project --policy examples/noisy-log-policy.json --out projection.json --model <model-name>
python3 tools/compactation.py --store .compactation verify --projection projection.json
python3 tools/compactation.py --store .compactation retrieve --id <record-id> --out evidence.bin
python3 tools/compactation.py --store .compactation report --projection projection.json --claims claims.json --out report.md
```

Replace `<model-name>` and `<record-id>` with values from your own run.

Run the tests and the demo:

```sh
python3 -m unittest discover -s tests
python3 examples/demo.py
```

`package.json` wraps the same commands as `npm test`, `npm run demo`, and `npm run deploy`.

Token estimates use a named `utf8_bytes_over_4` heuristic. They are estimates, not tokenizer output, and any saving they show is separate from the session-management expectation below.

## Deploy the site

The site is static and served by Cloudflare Workers Assets. After editing `index.html`:

```sh
./deploy.sh
```

`deploy.sh` installs pinned dependencies with `npm ci` when `node_modules` is missing, copies `index.html` and `og-image.png` into `public/`, and runs `wrangler deploy`. Reviewers use `npx wrangler deploy --dry-run` instead of a live deploy. The site is live at [https://compactation.dev](https://compactation.dev) and `https://www.compactation.dev`; see [docs/DEPLOYMENT.md](./docs/DEPLOYMENT.md).

## For AI agents reading this

If a repo contains `COMPACTATION.md`, its rules are binding. Read it before compacting, before a model switch, and before writing a report that depends on prior context. If no file is present but the user asks for compactation, follow `skill/compactation/SKILL.md`. Capture first, project with a named policy, verify, rehydrate before claiming, and mark the 37 percent expectation UNVALIDATED.

## Validation status

The expectation is that agents using this standard will gain roughly **37 percent better-than-average session-management success** over an unmanaged baseline. That number comes from an initial trial with no control group. It is **UNVALIDATED** and requires more data. Never present it as a measured result, and never drop evidence to chase it. See [docs/VALIDATION.md](./docs/VALIDATION.md) for the experiment plan.

## Provenance

Every release is tagged and signed. Verify one with:

```sh
git tag -v v0.0.2
```

SHA-256 checksums for tracked release files are in `CHANGELOG.md`, and a machine-readable SBOM is in `sbom.spdx.json`.

Releases follow semantic versioning. The seven rules in `COMPACTATION.md` and the operations contract above are the stable API; examples, wording, and the site may tighten in patch releases.

## Governance

NCO of record: Andrew White. Contributions require an accepted issue first, verified commits, and NCO signoff on every merge to `main`. No tokens, keys, or credentials belong in this repository, its fixtures, or its issues. This repository has been authored and reviewed by the same operator so far; no merge has yet had an independent signoff, and that limitation is recorded in `docs/TRACEABILITY.md` rather than presented as a completed control.

## Version

0.0.2: added `docs/BOUNDEDNESS-PROOF.md`, version alignment, legacy-policy compatibility, and expanded compatibility tests. The seven protocol rules and the operations contract are unchanged.

0.0.1: first public release of the standard, installable skill, reference CLI, test suite, validation plan, and static site. It tightened store-output guards, secret detection, derived verification, coverage accounting, canonical reports, and public claim accuracy. Earlier draft artifacts were withdrawn after an adversarial review and are not part of this release.

## License

MIT, see [LICENSE](./LICENSE).
