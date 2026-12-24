#!/usr/bin/env python3
"""Generate the SPDX SBOM and the current release checksum block.

Dev-only script. It excludes the changelog and SBOM from checksums so no file
contains its own hash. Earlier changelog sections are preserved.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.0"
CREATED = "2026-12-24T00:00:00Z"
LICENSE_SPDX = "LicenseRef-MITNCOAI-1.0"
RELEASE_DATE = "2026-12-24"
EXCLUDED = {
    "CHANGELOG.md",
    "sbom.spdx.json",
    ".git",
    "node_modules",
    ".wrangler",
    ".compactation",
    "__pycache__",
}
RELEASE_NOTES = [
    "- Make projections real compactation strategies: token budgets derived from "
    "`context_budget` and `context_fraction` (or `max_tokens_total`), priority and "
    "recency ordering, tail-biased bounds with honest byte spans, pinned `keep_ids` "
    "semantics, and a disjoint three-set `id_accounting` partition.",
    "- Fix `report` provenance and safety: verify-first refusal on all failed checks, "
    "store-wide citations so records omitted from a projection stay citable, derived "
    "summaries and context-state events cannot back a claim alone, `byte_ranges` "
    "support, and policy redaction applied to displayed evidence.",
    "- Add bounded `retrieve` byte ranges, the `context` command for context-state "
    "ledger events, `--expect-model` and `model_declared` checks on `verify` and "
    "`report`, and per-field metadata redaction that preserves a clean allow reason.",
    "- Overhaul `SKILL.md` and `default-protocol.md` around the compactation loop, "
    "bundle `compactation.py` and `default-policy.json` inside the skill with parity "
    "tests, and unify the canonical output block across all three documents.",
    "- Bump to v0.1.0 because operations and policy behavior changed (legacy "
    "`0.0.1`/`0.0.2` policy projections still re-derive and verify), and align all "
    "license labels and notices with `MITNCOAI-1.0` (`LicenseRef-MITNCOAI-1.0`). "
    "Closes #1.",
]


def tracked_files() -> list[Path]:
    """List release files from git, excluding ignored and excluded paths."""
    try:
        result = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, check=True,
        )
        candidates = [Path(line) for line in result.stdout.splitlines() if line.strip()]
    except (OSError, subprocess.CalledProcessError):
        candidates = [
            path.relative_to(ROOT) for path in ROOT.rglob("*") if path.is_file()
        ]
    release: list[Path] = []
    for relative in candidates:
        if any(part in EXCLUDED for part in relative.parts):
            continue
        if any(part.endswith(".pyc") for part in relative.parts):
            continue
        if (ROOT / relative).is_file():
            release.append(relative)
    return sorted(release, key=lambda path: path.as_posix())


def sha256(path: Path) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def spdx_id(name: str) -> str:
    safe = "".join(char if char.isalnum() else "-" for char in name)
    return f"SPDXRef-File-{safe.strip('-')}"


def make_sbom(files: list[Path]) -> None:
    package = {
        "SPDXID": "SPDXRef-Package-compactation",
        "name": "compactation",
        "versionInfo": VERSION,
        "supplier": "Person: Andrew White",
        "downloadLocation": "https://github.com/awdemos/compactation",
        "filesAnalyzed": False,
        "licenseConcluded": LICENSE_SPDX,
        "licenseDeclared": LICENSE_SPDX,
        "copyrightText": "Copyright (c) 2026 Andrew White",
        "externalRefs": [
            {
                "referenceCategory": "PACKAGE-MANAGER",
                "referenceType": "purl",
                "referenceLocator": f"pkg:github/awdemos/compactation@{VERSION}",
            }
        ],
    }
    entries = []
    for path in files:
        entries.append(
            {
                "fileName": f"./{path.as_posix()}",
                "SPDXID": spdx_id(path.as_posix()),
                "checksums": [{"algorithm": "SHA256", "checksumValue": sha256(path)}],
                "licenseConcluded": LICENSE_SPDX,
                "copyrightText": "Copyright (c) 2026 Andrew White",
            }
        )
    relationships = [
        {
            "spdxElementId": "SPDXRef-DOCUMENT",
            "relationshipType": "DESCRIBES",
            "relatedSpdxElement": "SPDXRef-Package-compactation",
        }
    ]
    relationships.extend(
        {
            "spdxElementId": "SPDXRef-Package-compactation",
            "relationshipType": "CONTAINS",
            "relatedSpdxElement": entry["SPDXID"],
        }
        for entry in entries
    )
    document = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": f"compactation-v{VERSION}",
        "documentNamespace": f"https://compactation.dev/spdx/compactation-v{VERSION}",
        "creationInfo": {
            "created": CREATED,
            "creators": ["Person: Andrew White", f"Tool: compactation-release-metadata-{VERSION}"],
            "licenseListVersion": "3.25",
        },
        "documentDescribes": ["SPDXRef-Package-compactation"],
        "packages": [package],
        "files": entries,
        "relationships": relationships,
    }
    (ROOT / "sbom.spdx.json").write_text(
        json.dumps(document, indent=2, sort_keys=False) + "\n", encoding="utf-8"
    )


def prior_history() -> str:
    """Return earlier version sections so a patch release keeps checksum history."""
    path = ROOT / "CHANGELOG.md"
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8")
    for match in re.finditer(r"(?m)^## \[v(\d+\.\d+\.\d+)\]", text):
        if match.group(1) != VERSION:
            return text[match.start():].rstrip() + "\n"
    return ""


def make_changelog(files: list[Path]) -> None:
    lines = [
        "# Changelog",
        "",
        "Semantic versioning (pre-1.0): the seven rule names and operations are the",
        "core contract. Operations or policy semantics that change behavior bump",
        "the minor version (for example v0.0.x to v0.1.0), while patch releases",
        "keep those contracts compatible. Legacy policy schemas keep their",
        "original derivation.",
        "",
        "## [Unreleased]",
        "",
        "- No unreleased changes.",
        "",
        f"## [v{VERSION}] - {RELEASE_DATE}",
        "",
        *RELEASE_NOTES,
        "",
        "Verification (`sha256sum`):",
        "",
        "```",
    ]
    for path in files:
        lines.append(f"{sha256(path)}  {path.as_posix()}")
    lines.extend(
        [
            "```",
            "",
            f"Verify the release with `git tag -v v{VERSION}`; the signed tag covers",
            "every tracked release file, including this changelog.",
            "",
            f"[v{VERSION}]: https://github.com/awdemos/compactation/releases/tag/v{VERSION}",
            "",
        ]
    )
    history = prior_history()
    if history:
        lines.extend([history.rstrip(), ""])
    (ROOT / "CHANGELOG.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    files = tracked_files()
    make_sbom(files)
    make_changelog(files)
    print(f"wrote SBOM and changelog for {len(files)} tracked files")


if __name__ == "__main__":
    main()
