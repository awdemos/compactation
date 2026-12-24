# Changelog

Semantic versioning (pre-1.0): the seven rule names and operations are the
core contract. Operations or policy semantics that change behavior bump
the minor version (for example v0.0.x to v0.1.0), while patch releases
keep those contracts compatible. Legacy policy schemas keep their
original derivation.

## [Unreleased]

- Move the compactation workflow command walkthrough, policy schema table, pressure tiers, and claims examples from `skills/compactation/SKILL.md` into `skills/compactation/references/operations.md`, leaving a condensed controller in the auto-loaded `SKILL.md` (~1.8K tokens less in every agent prompt). Content preserved verbatim in the reference; on-demand via skill_view. `SKILL.md` keeps the binding Protocol, output format block, and exit_reason semantics. (Docs-only; no protocol or policy change.)
- Rename `skill/` to `skills/` so the installable skill follows the canonical Hermes/skills.sh path convention (`skills/<name>/`), matching the sibling awdemos standard repos. Live references updated in `AGENTS.md`, `README.md`, `COMPACTATION.md`, `docs/`, and `tests/`; the released `v0.1.0` checksum block and `sbom.spdx.json` still describe tag `v0.1.0` and keep their historical paths. Install identifier becomes `awdemos/compactation/skills/compactation`.
- Add Hermes skill metadata (`version`, `author`, `license`, `platforms`, `metadata.hermes` with `upstream` repo/path pointer) to `skills/compactation/SKILL.md`, matching the canonical shape in awdemos/loopsandgraphs. (Docs/metadata-only; no protocol or policy change.)

- Add root `AGENTS.md` with repository invariants, sync rules, reviewer commands, governance, and the signed-tag-before-deploy release gate order.
- Add a copy-paste adopter `AGENTS.md` snippet to `README.md` so harnesses that only auto-load `AGENTS.md`/`ASSISTANT.md` pick up `COMPACTATION.md` in adopting repos. (Docs-only; `v0.1.0` release checksums and SBOM still describe tag `v0.1.0`.)

## [v0.1.0] - 2026-12-24

- Make projections real compactation strategies: token budgets derived from `context_budget` and `context_fraction` (or `max_tokens_total`), priority and recency ordering, tail-biased bounds with honest byte spans, pinned `keep_ids` semantics, and a disjoint three-set `id_accounting` partition.
- Fix `report` provenance and safety: verify-first refusal on all failed checks, store-wide citations so records omitted from a projection stay citable, derived summaries and context-state events cannot back a claim alone, `byte_ranges` support, and policy redaction applied to displayed evidence.
- Add bounded `retrieve` byte ranges, the `context` command for context-state ledger events, `--expect-model` and `model_declared` checks on `verify` and `report`, and per-field metadata redaction that preserves a clean allow reason.
- Overhaul `SKILL.md` and `default-protocol.md` around the compactation loop, bundle `compactation.py` and `default-policy.json` inside the skill with parity tests, and unify the canonical output block across all three documents.
- Bump to v0.1.0 because operations and policy behavior changed (legacy `0.0.1`/`0.0.2` policy projections still re-derive and verify), and align all license labels and notices with `MITNCOAI-1.0` (`LicenseRef-MITNCOAI-1.0`). Closes #1.

Verification (`sha256sum`):

```
72a0e0173e015efa11b48ab2411510c207b3b903ac80f724a2c36001e22fcbfb  .gitignore
4aa6c46c6708696cbf331b2c29a0e8a6ebb6592d4ac692ca5dd5f6daca83ef48  ADVERSARIAL_REVIEW.md
33aa01e535693ca9bcb83b1023e5a4b8cb4b2693a0d3310db78e22b1e2affa82  COMPACTATION.md
44f8473a1878a8f3a1181d7834de1c503d99b1950fdfe8335c9870f7df77797b  CONTRIBUTING.md
aabc20ad7490ae8efb6abc0897f39e0fee8a6a866adcdb1dab813b4ee2420c55  LICENSE
a087e556ed427334e11a24ee5209697b7e60f48c23c168fc318b08aa1c8b571d  README.md
8f4f667ad2b227f03fb572f837ca074b40cafef41542441da0426b991e8ed6dd  SECURITY.md
8782f4d465643d56e35cc1ae5448c24714a160329e8282993889ad96936070d2  deploy.sh
821a50bd90654d7f66da1493c154c0374328e7d9899307a161844598bd7cacdc  docs/BOUNDEDNESS-PROOF.md
cbac37307f9789cbc7242bfbb5bc2569bbea3493aca0b070fb87597e32a46351  docs/DEPLOYMENT.md
a49c431ed0b5685464976295547ae44628d84684894617f69fd1d2b6080cbe94  docs/DESIGN.md
e89e83c46cbaa7c5fbd70eb0b14b4508122547ec14bcfcd2635e8080a57e30ab  docs/TRACEABILITY.md
7665e510265dd3fb46df883a7a0c884eb208d2c46fd8fe1b2844d84d439d0ee0  docs/VALIDATION.md
bf713180894ddc541d12d28cbc437ffd805513c4b424c25473f5284336f367f9  examples/demo.py
9f3617cd4800d93cb90e5c2e5e180df9251d2490f4ebc451c0c8085733f51ac7  examples/noisy-log-policy.json
649a19161efefe74f193ae5fa76010da64c7e9f5d9f1b378e46f5f3a45af9f8c  index.html
3fd985836b78bd045afa3529d9becb90124ddef08a74b040709b4e50c8579d39  og-image.png
0a6489e88fb8d9a47b6879ee1af29bc0f471a506fd0153a2e2a8cfad1819621a  package-lock.json
ddc8f01ef7fb2cfdd6840053e18402e1e8975b12fe6c551311e8be3816214c23  package.json
649a19161efefe74f193ae5fa76010da64c7e9f5d9f1b378e46f5f3a45af9f8c  public/index.html
3fd985836b78bd045afa3529d9becb90124ddef08a74b040709b4e50c8579d39  public/og-image.png
526afec6188cc3922b8ded08a0b53f4c5d8752092674bb3a0b14b024e73e2f0d  skill/compactation/SKILL.md
48cd3b5417291e74d97566e150791a7d924936baab375aa7b78bb917fffb6599  skill/compactation/compactation.py
6d79bd7726c14ef28713c785648cb88384d0a026d5ec3ecfd3dffcc9b78d863d  skill/compactation/default-policy.json
3c3a24a4a99264cf692e4577fd665c44fe79cc3e827698455e8a5ddaa5a583b4  skill/compactation/default-protocol.md
2451f6557c6a46807259dda571e9a6acde6bad7af82bb36a31603f7a3e3949f7  tests/test_compactation.py
48cd3b5417291e74d97566e150791a7d924936baab375aa7b78bb917fffb6599  tools/compactation.py
8e5555d88714ddfef5fa0cf2ce6500648cfe355cf44d8ec6af57c1729e49d788  tools/make_og_image.py
d0defb7aec58979e62e1f44cf0d75641d8ff7a4d9cb12d2a7761ea9879563e8e  tools/make_release_metadata.py
e9fc30fdf81ed0837fb8c619462fa9eb6c11472c2019cb34d4bb54188bb7e073  wrangler.toml
```

Verify the release with `git tag -v v0.1.0`; the signed tag covers
every tracked release file, including this changelog.

[v0.1.0]: https://github.com/awdemos/compactation/releases/tag/v0.1.0

## [v0.0.2] - 2026-11-26

- Add `docs/BOUNDEDNESS-PROOF.md`: a short proof that correctness requires bounded operations, budget and model scope, and guarded paths.
- Bump the contract, CLI, example policy, package metadata, and site to v0.0.2; the seven rules and operations contract are unchanged.
- Keep `compactation/policy/0.0.1` policies valid while emitting and documenting `compactation/policy/0.0.2`.
- Add regression tests for legacy policy acceptance and the current projection schema; preserve earlier changelog checksum history.

Verification (`sha256sum`):

```
2beaa8924ba22e618c141d342532ab237e7660016266381e25a994dd5eedd88c  .gitignore
4aa6c46c6708696cbf331b2c29a0e8a6ebb6592d4ac692ca5dd5f6daca83ef48  ADVERSARIAL_REVIEW.md
c11dbce8ced90d4cf4eacf2dbef46ed0d4e21a1213a048a20a4f135616f715fa  COMPACTATION.md
44f8473a1878a8f3a1181d7834de1c503d99b1950fdfe8335c9870f7df77797b  CONTRIBUTING.md
44015a2f28572408fc4f095e56fde4ddc1c361cfc708f9bbf27ddee55f294db1  LICENSE
d9f3316fa10f0ed773c8b8bf4a5ee3e2c2370fc1aa74af11e3f8815cac825a17  README.md
8f4f667ad2b227f03fb572f837ca074b40cafef41542441da0426b991e8ed6dd  SECURITY.md
8782f4d465643d56e35cc1ae5448c24714a160329e8282993889ad96936070d2  deploy.sh
f0700bd85122be1876fe1c0f064038eca8ad6c2e3abd4437eec52cbf3ae4198f  docs/BOUNDEDNESS-PROOF.md
90798f6cd2a67bad5db761f190ad184cde251a5b5503d0c634a1206831009d76  docs/DEPLOYMENT.md
2f63c9d6738bb95db93fbe0b51f9e28eebdec10b244e22d3444657b5711d6b97  docs/DESIGN.md
8243a225ede8bb2f568e84b83aaf9a121583a0d893953042a7f8550dea21290c  docs/TRACEABILITY.md
8966fe7b766b09732ba26c8e075abbed6d595311dadfa24478d62e357790b641  docs/VALIDATION.md
bf713180894ddc541d12d28cbc437ffd805513c4b424c25473f5284336f367f9  examples/demo.py
ae2e995eb46a87069637e8a208a376ace15c475d33e2e421cf3891e6f0c6bbdc  examples/noisy-log-policy.json
7531b9eeac9e8ffc34c42c0067cbdfb4e25e26bc071e1583e3a69f1252d5cd7a  index.html
3fd985836b78bd045afa3529d9becb90124ddef08a74b040709b4e50c8579d39  og-image.png
3e552b00208a7f983f8e07f856b6eacfafda5424256940b1ffd9d6f4cf4e27ba  package-lock.json
f5391bfe128471b34c29186addd0b80a4985535cfdbac2f2085edea32ebff1a9  package.json
7531b9eeac9e8ffc34c42c0067cbdfb4e25e26bc071e1583e3a69f1252d5cd7a  public/index.html
3fd985836b78bd045afa3529d9becb90124ddef08a74b040709b4e50c8579d39  public/og-image.png
05a99cbf6a9d0bc4b2bbcbc6cabb415654d0b50f7297a028392cc4cfcac2e3e0  skill/compactation/SKILL.md
8fcc75263919e969e05e6ed352a3e17a5fdceaa5354adef1d959012de863b82a  skill/compactation/default-protocol.md
c88d24b41b38ee752056edea53afeb1873464ab6f183084cd69f0ce86a11a5e3  tests/test_compactation.py
71efe481da7901630e245cd39acd6c2a45ecfbe7e5f063091edf0a733e263a92  tools/compactation.py
8e5555d88714ddfef5fa0cf2ce6500648cfe355cf44d8ec6af57c1729e49d788  tools/make_og_image.py
f694abeb84eac0b13d4d4eca7fbdcce21fce858c9959d434718e8a3314723289  tools/make_release_metadata.py
e9fc30fdf81ed0837fb8c619462fa9eb6c11472c2019cb34d4bb54188bb7e073  wrangler.toml
```

Verify the release with `git tag -v v0.0.2`; the signed tag covers
every tracked release file, including this changelog.

[v0.0.2]: https://github.com/awdemos/compactation/releases/tag/v0.0.2

## [v0.0.1] - 2026-11-26

- Reset release after an adversarial review; withdrawn draft artifacts are excluded.
- Refuse store-internal `--out` targets for `project`, `retrieve`, and `report`.
- Broaden secret detection to common credential formats, encodings, and metadata.
- Re-derive projections from store bytes during `verify` so hand-edited fields fail.
- Fix coverage double-counting and classify unbalanced results as stalls.
- Emit the canonical report shape, byte spans, and declared context budget.
- Tighten secret detection so git SHAs and placeholders are not refused while key-name variants, quoted keys, and metadata are covered.
- Bound redaction regexes against catastrophic backtracking and verify a projection before rendering a report from it.
- Fail closed on malformed ledger events and byte-count mismatches; redact secret-like reason, model, and kind metadata.
- Accept --store on either side of the subcommand; document accepted risks.
- Correct public version and governance claims; add regression tests.

Verification (`sha256sum`):

```
2beaa8924ba22e618c141d342532ab237e7660016266381e25a994dd5eedd88c  .gitignore
4aa6c46c6708696cbf331b2c29a0e8a6ebb6592d4ac692ca5dd5f6daca83ef48  ADVERSARIAL_REVIEW.md
9c1039314d931e0681f932e7d445c6c9dbc32a7492bad0c346d43c4cc77ab943  COMPACTATION.md
44f8473a1878a8f3a1181d7834de1c503d99b1950fdfe8335c9870f7df77797b  CONTRIBUTING.md
44015a2f28572408fc4f095e56fde4ddc1c361cfc708f9bbf27ddee55f294db1  LICENSE
a1e855484da879b285d00aada233e706ea535f63652b8ccc816d64fe25059239  README.md
8f4f667ad2b227f03fb572f837ca074b40cafef41542441da0426b991e8ed6dd  SECURITY.md
8782f4d465643d56e35cc1ae5448c24714a160329e8282993889ad96936070d2  deploy.sh
7b84db200a26c735dafb8e5ff5d2e9cef9f96b3d63fd89bf57f1636aed4efbd5  docs/DEPLOYMENT.md
6cc955c646af45124248de0a109fc1c61aa3351642da2fa06652adc5998fbb09  docs/DESIGN.md
f72e55c3ae65defd8c48539ab9a52e4f4b31eb26ae67770e913823c866636335  docs/TRACEABILITY.md
8966fe7b766b09732ba26c8e075abbed6d595311dadfa24478d62e357790b641  docs/VALIDATION.md
bf713180894ddc541d12d28cbc437ffd805513c4b424c25473f5284336f367f9  examples/demo.py
45c3a2532418f8d19b3fc065fe7ea27107246df7ace6302c352677fbe7c56336  examples/noisy-log-policy.json
967c3f58b244247e2ac49c20005637ae7a9cc0d46d877cc35e3614a876bf1a86  index.html
3fd985836b78bd045afa3529d9becb90124ddef08a74b040709b4e50c8579d39  og-image.png
bffc19b7871d0c5a7cb3319fcacfcd13b13e40733aff53eaba6dbadb449c6f22  package-lock.json
364212ee917e84b73f888039592b328baf1f34498287de7361131f97f0daebfb  package.json
967c3f58b244247e2ac49c20005637ae7a9cc0d46d877cc35e3614a876bf1a86  public/index.html
3fd985836b78bd045afa3529d9becb90124ddef08a74b040709b4e50c8579d39  public/og-image.png
05a99cbf6a9d0bc4b2bbcbc6cabb415654d0b50f7297a028392cc4cfcac2e3e0  skill/compactation/SKILL.md
8fcc75263919e969e05e6ed352a3e17a5fdceaa5354adef1d959012de863b82a  skill/compactation/default-protocol.md
cc9b5cfdef5ecf2476b0cf09284409f8abcddf1bd6dabb59f6506e0d58290a41  tests/test_compactation.py
b5c41a3f36693395b4727b2af2d59773dbdb9aef01cf6b03178608b1c663997f  tools/compactation.py
8e5555d88714ddfef5fa0cf2ce6500648cfe355cf44d8ec6af57c1729e49d788  tools/make_og_image.py
24bc3f632d60f68380eaa9f077282622c0c5eee89f0d5cfa7941a8e306d7773c  tools/make_release_metadata.py
e9fc30fdf81ed0837fb8c619462fa9eb6c11472c2019cb34d4bb54188bb7e073  wrangler.toml
```

Verify the release with `git tag -v v0.0.1`; the signed tag covers
every tracked release file, including this changelog.

[v0.0.1]: https://github.com/awdemos/compactation/releases/tag/v0.0.1
