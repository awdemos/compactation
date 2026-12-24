# Changelog

Semantic versioning (pre-1.0): the seven rule names and operations are the
core contract. Operations or policy semantics that change behavior bump
the minor version (for example v0.0.x to v0.1.0), while patch releases
keep those contracts compatible. Legacy policy schemas keep their
original derivation.

## [Unreleased]

- No unreleased changes.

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
0c0c1fea59d35af4c9c66675c24ded3e1ef0ebca48af8ac7c67dc7b138948c72  COMPACTATION.md
44f8473a1878a8f3a1181d7834de1c503d99b1950fdfe8335c9870f7df77797b  CONTRIBUTING.md
aabc20ad7490ae8efb6abc0897f39e0fee8a6a866adcdb1dab813b4ee2420c55  LICENSE
1d5c452e758a2a59d76f85fdc6f746b2a1fa2c390557a1162eb7380a6483b5fd  README.md
8f4f667ad2b227f03fb572f837ca074b40cafef41542441da0426b991e8ed6dd  SECURITY.md
8782f4d465643d56e35cc1ae5448c24714a160329e8282993889ad96936070d2  deploy.sh
821a50bd90654d7f66da1493c154c0374328e7d9899307a161844598bd7cacdc  docs/BOUNDEDNESS-PROOF.md
cbac37307f9789cbc7242bfbb5bc2569bbea3493aca0b070fb87597e32a46351  docs/DEPLOYMENT.md
ea3a0ea0004b9c5754a2db69d59585aecc2fba8487f806ca39f09a8b72e28277  docs/DESIGN.md
5ac0fc6cf4ba83cd631d5b17084f2cbb4695753c900774b7d5f15ed547485456  docs/TRACEABILITY.md
7665e510265dd3fb46df883a7a0c884eb208d2c46fd8fe1b2844d84d439d0ee0  docs/VALIDATION.md
bf713180894ddc541d12d28cbc437ffd805513c4b424c25473f5284336f367f9  examples/demo.py
9f3617cd4800d93cb90e5c2e5e180df9251d2490f4ebc451c0c8085733f51ac7  examples/noisy-log-policy.json
e174fc76a012325b83181c05c8a39c8ab7b142af094c09b9686bf8b6828d6dc6  index.html
3fd985836b78bd045afa3529d9becb90124ddef08a74b040709b4e50c8579d39  og-image.png
0a6489e88fb8d9a47b6879ee1af29bc0f471a506fd0153a2e2a8cfad1819621a  package-lock.json
ddc8f01ef7fb2cfdd6840053e18402e1e8975b12fe6c551311e8be3816214c23  package.json
e174fc76a012325b83181c05c8a39c8ab7b142af094c09b9686bf8b6828d6dc6  public/index.html
3fd985836b78bd045afa3529d9becb90124ddef08a74b040709b4e50c8579d39  public/og-image.png
f8c5074c4d99e323d21efcc7a2a688de63789cb9f2fca62e02accdbf767f4cb1  skill/compactation/SKILL.md
37b8dbffa805157fff1e2d8e50de07461d3d9c91d6bd574976b71d9251ec101b  skill/compactation/compactation.py
6d79bd7726c14ef28713c785648cb88384d0a026d5ec3ecfd3dffcc9b78d863d  skill/compactation/default-policy.json
3c3a24a4a99264cf692e4577fd665c44fe79cc3e827698455e8a5ddaa5a583b4  skill/compactation/default-protocol.md
470275f7163e22fb6095d46faf33de9767c66898e5d57becb79b2c2224c41d94  tests/test_compactation.py
37b8dbffa805157fff1e2d8e50de07461d3d9c91d6bd574976b71d9251ec101b  tools/compactation.py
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
