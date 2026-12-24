"""Tests for the COMPACTATION.md reference implementation."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "compactation.py"
SPEC = importlib.util.spec_from_file_location("compactation", TOOL)
if SPEC is None or SPEC.loader is None:  # pragma: no cover
    raise RuntimeError("cannot load compactation.py")
compactation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(compactation)


class CompactationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.store = compactation.Store(self.root / "store")
        self.store.init()

    def run_cli(self, *args: str, data: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [sys.executable, str(TOOL), "--store", str(self.store.root), *args],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def policy(self, **overrides: object) -> dict[str, object]:
        value: dict[str, object] = {
            "schema": "compactation/policy/0.1.0",
            "name": "test-policy",
            "keep_ids": [],
            "drop_kinds": [],
            "redact": [],
            "dedupe": True,
            "max_chars_per_record": 4000,
            "max_chars_total": 20000,
        }
        value.update(overrides)
        path = self.root / "policy.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        return value

    def capture_bytes(self, data: bytes, kind: str = "log") -> str:
        return self.store.put_object(data)

    def project(self, **overrides: object) -> tuple[dict[str, object], int]:
        self.policy(**overrides)
        result = self.run_cli(
            "project", "--policy", str(self.root / "policy.json"), "--model", "test-model"
        )
        return json.loads(result.stdout), result.returncode

    def test_init_is_idempotent_and_non_destructive(self) -> None:
        self.store.append({"id": compactation.digest(b"a"), "bytes": 1})
        before = self.store.ledger.read_bytes()
        self.store.init()
        self.assertEqual(self.store.ledger.read_bytes(), before)

    def test_capture_id_is_sha256_of_bytes(self) -> None:
        data = b"hello evidence\n"
        record_id = self.capture_bytes(data)
        self.assertEqual(record_id, compactation.digest(data))
        self.assertEqual(self.store.get_object(record_id), data)

    def test_capture_via_cli_is_idempotent(self) -> None:
        first = self.run_cli("capture", "--file", "-", data=b"same bytes")
        second = self.run_cli("capture", "--file", "-", data=b"same bytes")
        self.assertEqual(first.returncode, 0)
        self.assertEqual(second.returncode, 0)
        self.assertEqual(json.loads(first.stdout)["id"], json.loads(second.stdout)["id"])
        self.assertEqual(len(self.store.events()), 1)

    def test_ledger_is_append_only_prefix(self) -> None:
        first_id = self.capture_bytes(b"first")
        self.store.append({"id": first_id, "bytes": 5})
        second_id = self.capture_bytes(b"second")
        self.store.append({"id": second_id, "bytes": 6})
        events = self.store.events()
        self.assertEqual([e["id"] for e in events], [first_id, second_id])

    def test_retrieve_returns_exact_bytes(self) -> None:
        data = b"line one\nline two\n"
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        result = self.run_cli("retrieve", "--id", record_id)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, data)

    def test_retrieve_rejects_bad_id(self) -> None:
        result = self.run_cli("retrieve", "--id", "../etc/passwd")
        self.assertEqual(result.returncode, compactation.EXIT_INPUT)

    def test_retrieve_detects_tampered_object(self) -> None:
        record_id = self.capture_bytes(b"original")
        path = self.store.object_path(record_id)
        path.write_bytes(b"tampered")
        result = self.run_cli("retrieve", "--id", record_id)
        self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)

    def test_secret_detection_refuses_capture(self) -> None:
        result = self.run_cli(
            "capture", "--file", "-", data=b"token ghp_abcdefghijklmnopqrstuvwxyz0123456789"
        )
        self.assertEqual(result.returncode, compactation.EXIT_REFUSED)
        self.assertIn("github_token", result.stderr.decode())

    def test_secret_detection_allows_explicit_reason(self) -> None:
        result = self.run_cli(
            "capture",
            "--file", "-",
            "--allow-secrets",
            "--reason",
            "synthetic fixture for redaction test",
            data=b"ghp_abcdefghijklmnopqrstuvwxyz0123456789",
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(self.store.events()), 1)

    def test_projection_is_deterministic(self) -> None:
        data = b"stable evidence\n"
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        first, code_one = self.project()
        second, code_two = self.project()
        self.assertEqual((code_one, code_two), (0, 0))
        self.assertEqual(first["id"], second["id"])

    def test_projection_covers_all_captured_bytes(self) -> None:
        for index in range(3):
            data = f"record {index}\n".encode()
            record_id = self.capture_bytes(data)
            self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, code = self.project()
        self.assertEqual(code, 0)
        coverage = projection["core"]["coverage"]
        self.assertTrue(coverage["balanced"])
        self.assertEqual(
            coverage["captured_bytes"],
            coverage["referenced_bytes"] + coverage["declared_omitted_bytes"],
        )

    def test_dedupe_declares_omission(self) -> None:
        data = b"repeated line\nrepeated line\nunique line\n"
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, code = self.project()
        self.assertEqual(code, 0)
        self.assertEqual(len(projection["core"]["records"]), 1)
        self.assertTrue(any(o["policy"] == "dedupe" for o in projection["core"]["omissions"]))
        self.assertIn("unique line", projection["core"]["records"][0]["excerpt"])
        self.assertEqual(self.store.get_object(record_id), data)

    def test_redaction_does_not_mutate_stored_object(self) -> None:
        data = b"visible token=secret-string end\n"
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, code = self.project(
            redact=[{"pattern": "secret-[a-z]+", "replacement": "[REDACTED]"}]
        )
        self.assertEqual(code, 0)
        self.assertIn("[REDACTED]", projection["core"]["records"][0]["excerpt"])
        self.assertEqual(self.store.get_object(record_id), data)
        self.assertTrue(projection["core"]["redactions"])

    def test_bounds_declares_truncation(self) -> None:
        data = b"x" * 200
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, code = self.project(max_chars_per_record=50)
        self.assertEqual(code, 0)
        self.assertTrue(any(o["policy"] == "bounds" for o in projection["core"]["omissions"]))
        self.assertEqual(len(projection["core"]["records"][0]["excerpt"]), 50)

    def test_total_budget_exits_budget_not_green(self) -> None:
        for index in range(3):
            data = f"record {index} " * 20
            record_id = self.capture_bytes(data.encode())
            self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, code = self.project(max_chars_total=40)
        self.assertEqual(code, 0)
        self.assertEqual(projection["core"]["exit_reason"], "budget")

    def test_verify_passes_on_green_projection(self) -> None:
        data = b"verify me\n"
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, code = self.project()
        self.assertEqual(code, 0)
        path = self.root / "projection.json"
        path.write_text(json.dumps(projection), encoding="utf-8")
        result = self.run_cli("verify", "--projection", str(path))
        self.assertEqual(result.returncode, 0)
        self.assertTrue(json.loads(result.stdout)["pass"])

    def test_verify_fails_on_tampered_object(self) -> None:
        data = b"verify me\n"
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, _code = self.project()
        path = self.root / "projection.json"
        path.write_text(json.dumps(projection), encoding="utf-8")
        self.store.object_path(record_id).write_bytes(b"changed")
        result = self.run_cli("verify", "--projection", str(path))
        self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)
        self.assertFalse(json.loads(result.stdout)["pass"])

    def test_verify_fails_on_changed_projection_core(self) -> None:
        data = b"verify me\n"
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, _code = self.project()
        projection["core"]["model"] = "different-model"
        path = self.root / "projection.json"
        path.write_text(json.dumps(projection), encoding="utf-8")
        result = self.run_cli("verify", "--projection", str(path))
        self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)

    def test_report_cites_rehydrated_evidence(self) -> None:
        data = b"error at line 42: null pointer\n"
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, _code = self.project()
        projection_path = self.root / "projection.json"
        projection_path.write_text(json.dumps(projection), encoding="utf-8")
        claims_path = self.root / "claims.json"
        claims_path.write_text(
            json.dumps([{"claim": "the failure is a null pointer", "record_ids": [record_id]}]),
            encoding="utf-8",
        )
        result = self.run_cli(
            "report", "--projection", str(projection_path), "--claims", str(claims_path)
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn(record_id[:16].encode(), result.stdout)
        self.assertIn(b"null pointer", result.stdout)
        self.assertIn(b"Validation status: unvalidated", result.stdout)

    def test_report_marks_uncited_claim_unverified(self) -> None:
        data = b"evidence\n"
        record_id = self.capture_bytes(data)
        self.store.append({"id": record_id, "hash": record_id, "bytes": len(data), "kind": "log"})
        projection, _code = self.project()
        projection_path = self.root / "projection.json"
        projection_path.write_text(json.dumps(projection), encoding="utf-8")
        claims_path = self.root / "claims.json"
        claims_path.write_text(
            json.dumps([{"claim": "uncited assertion", "record_ids": []}]), encoding="utf-8"
        )
        result = self.run_cli(
            "report", "--projection", str(projection_path), "--claims", str(claims_path)
        )
        self.assertEqual(result.returncode, compactation.EXIT_POLICY)
        self.assertIn(b"UNVERIFIED - uncited assertion", result.stdout)

    def test_estimate_uses_named_heuristic(self) -> None:
        source = self.root / "source.txt"
        source.write_bytes(b"12345678")
        result = self.run_cli("estimate", str(source))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["estimated_tokens"], 2)

    def test_help_and_version(self) -> None:
        result = subprocess.run(
            [sys.executable, str(TOOL), "--version"], capture_output=True, check=False
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"0.1.0", result.stdout)

    def test_legacy_policy_schema_is_accepted(self) -> None:
        record_id = self._record(b"legacy policy evidence\n")
        self.policy(
            schema="compactation/policy/0.0.1", keep_ids=[record_id]
        )
        result = self.run_cli(
            "project", "--policy", str(self.root / "policy.json"), "--model", "test-model"
        )
        self.assertEqual(result.returncode, 0)
        projection = json.loads(result.stdout)
        self.assertEqual(
            projection["core"]["policy_object"]["schema"], "compactation/policy/0.0.1"
        )

        projection_path = self.root / "legacy-projection.json"
        projection_path.write_text(json.dumps(projection), encoding="utf-8")
        verified = self.run_cli("verify", "--projection", str(projection_path))
        self.assertEqual(verified.returncode, 0)
        self.assertTrue(json.loads(verified.stdout)["pass"])

        claims_path = self.root / "legacy-claims.json"
        claims_path.write_text(
            json.dumps([{"claim": "legacy policy evidence is cited", "record_ids": [record_id]}]),
            encoding="utf-8",
        )
        reported = self.run_cli(
            "report", "--projection", str(projection_path), "--claims", str(claims_path)
        )
        self.assertEqual(reported.returncode, 0)
        self.assertIn(record_id[:16].encode(), reported.stdout)

    def test_projection_uses_current_schema(self) -> None:
        self._record(b"current schema evidence\n")
        projection, code = self.project()
        self.assertEqual(code, 0)
        self.assertEqual(projection["schema"], "compactation/0.1.0")


    def _record(self, data: bytes, kind: str = "log") -> str:
        record_id = self.capture_bytes(data)
        self.store.append(
            {"id": record_id, "hash": record_id, "bytes": len(data), "kind": kind}
        )
        return record_id

    def _projection_file(self) -> Path:
        projection, _code = self.project()
        path = self.root / "projection.json"
        path.write_text(json.dumps(projection), encoding="utf-8")
        return path

    def test_output_paths_cannot_mutate_store(self) -> None:
        first = self._record(b"alpha evidence\n")
        second = self._record(b"beta evidence\n")
        self.policy()
        policy_path = self.root / "policy.json"
        ledger_before = self.store.ledger.read_bytes()
        object_before = self.store.object_path(second).read_bytes()

        project = self.run_cli(
            "project", "--policy", str(policy_path), "--out", str(self.store.ledger)
        )
        retrieve = self.run_cli(
            "retrieve", "--id", first, "--out", str(self.store.object_path(second))
        )
        projection_path = self._projection_file()
        claims_path = self.root / "claims.json"
        claims_path.write_text("[]", encoding="utf-8")
        report = self.run_cli(
            "report", "--projection", str(projection_path),
            "--claims", str(claims_path), "--out", str(self.store.ledger),
        )

        for result in (project, retrieve, report):
            self.assertEqual(result.returncode, compactation.EXIT_INPUT)
        self.assertEqual(self.store.ledger.read_bytes(), ledger_before)
        self.assertEqual(self.store.object_path(second).read_bytes(), object_before)

    def test_secret_detection_covers_common_formats(self) -> None:
        payloads = [
            b"ASIA1234567890ABCDEF",
            b"sk-abcdefghijklmnopqrstuvwxyz1234",
            b"sk-ant-abcdefghijklmnopqrstuvwxyz12",
            b"github_pat_abcdefghijklmnopqrstuvwxyz12",
            b"-----BEGIN ENCRYPTED PRIVATE KEY-----",
            "ghp_abcdefghijklmnopqrstuvwxyz0123456789".encode("utf-16-le"),
            b"api_key=abcdefghijklmnop",
        ]
        for payload in payloads:
            with self.subTest(payload=payload[:20]):
                result = self.run_cli("capture", "--file", "-", data=payload)
                self.assertEqual(result.returncode, compactation.EXIT_REFUSED)

    def test_secret_detection_scans_metadata_and_redacts_it(self) -> None:
        token = b"ghp_abcdefghijklmnopqrstuvwxyz0123456789"
        refused = self.run_cli(
            "capture", "--file", "-", "--note", token.decode(), data=b"clean bytes\n"
        )
        self.assertEqual(refused.returncode, compactation.EXIT_REFUSED)

        allowed = self.run_cli(
            "capture", "--file", "-", "--note", token.decode(),
            "--allow-secrets", "--reason", "synthetic metadata fixture",
            data=b"clean bytes\n",
        )
        self.assertEqual(allowed.returncode, 0)
        events = self.store.events()
        self.assertEqual(len(events), 1)
        self.assertNotIn(token.decode(), events[0]["note"])
        self.assertNotIn(token.decode(), events[0]["source"])

    def test_verify_rejects_forged_projection(self) -> None:
        self._record(b"original evidence\n")
        path = self._projection_file()

        for field in ("coverage", "excerpt"):
            with self.subTest(field=field):
                projection = json.loads(path.read_text(encoding="utf-8"))
                if field == "coverage":
                    projection["core"]["coverage"]["captured_bytes"] -= 1
                else:
                    projection["core"]["records"][0]["excerpt"] = "fabricated"
                    projection["core"]["records"][0]["excerpt_hash"] = compactation.digest(
                        b"fabricated"
                    )
                projection["id"] = compactation.digest(
                    compactation.canonical_json(projection["core"])
                )
                path.write_text(json.dumps(projection), encoding="utf-8")
                result = self.run_cli("verify", "--projection", str(path))
                self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)
                checks = json.loads(result.stdout)["checks"]
                derived = next(
                    item for item in checks
                    if item["check"] == "derived_from_store_and_policy"
                )
                self.assertFalse(derived["pass"])

    def test_total_bounds_after_redaction_counts_bytes_once(self) -> None:
        self._record(b"https://example.com/a/very/long/path " + b"x" * 40)
        projection, code = self.project(
            redact=[{"pattern": "https://[^ ]+", "replacement": "[URL]"}],
            max_chars_total=1,
        )
        self.assertEqual(code, 0)
        coverage = projection["core"]["coverage"]
        self.assertTrue(coverage["balanced"])
        self.assertEqual(coverage["declared_omitted_bytes"], coverage["captured_bytes"])
        self.assertEqual(coverage["referenced_bytes"], 0)

    def test_expanding_redaction_is_refused(self) -> None:
        self._record(b"short\n")
        self.policy(
            redact=[{"pattern": "short", "replacement": "much longer replacement"}]
        )
        result = self.run_cli("project", "--policy", str(self.root / "policy.json"))
        self.assertEqual(result.returncode, compactation.EXIT_POLICY)
        self.assertIn(b"expands bytes", result.stderr)

    def test_report_uses_canonical_field_names(self) -> None:
        data = b"error at line 42: null pointer\n"
        record_id = self._record(data)
        projection_path = self._projection_file()
        claims_path = self.root / "claims.json"
        claims_path.write_text(
            json.dumps([{"claim": "null pointer", "record_ids": [record_id]}]),
            encoding="utf-8",
        )
        result = self.run_cli(
            "report", "--projection", str(projection_path), "--claims", str(claims_path)
        )
        self.assertEqual(result.returncode, 0)
        report = result.stdout.decode()
        for field in (
            "## Compactation - ", "Model: ", "Status: ", "Projection: ", "Coverage: ",
            "Records: ", "Omitted: ", "Redactions: ", "Token estimate: ",
            "Rehydrated for decisions: ", "Integrity: ", "UNVERIFIED: ",
            "Validation status: unvalidated (see docs/VALIDATION.md)",
        ):
            self.assertIn(field, report)

    def test_projection_declares_context_budget(self) -> None:
        self._record(b"budget evidence\n")
        projection, code = self.project()
        self.assertEqual(code, 0)
        core = projection["core"]
        self.assertEqual(core["context_budget"], "advisory-unknown")
        self.assertFalse(core["budget_enforced"])

    def test_span_counts_bytes_not_characters(self) -> None:
        data = "héllo wörld evidence ünicode\n".encode("utf-8")
        self._record(data)
        projection, code = self.project()
        self.assertEqual(code, 0)
        span = projection["core"]["records"][0]["span"]
        self.assertEqual(span["end"], len(data))
        self.assertEqual(span["total"], len(data))

    def test_malformed_ledger_hash_is_structured(self) -> None:
        record_id = self.capture_bytes(b"valid bytes")
        self.store.append({"id": record_id, "hash": "not-a-hash", "bytes": 11})
        self.policy()
        result = self.run_cli(
            "project", "--policy", str(self.root / "policy.json")
        )
        self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_redaction_pattern_complexity_is_bounded(self) -> None:
        self._record(b"aaaa\n")
        self.policy(redact=[{"pattern": "(a+)+$", "replacement": "x"}])
        result = self.run_cli("project", "--policy", str(self.root / "policy.json"))
        self.assertEqual(result.returncode, compactation.EXIT_INPUT)
        self.assertIn(b"nested quantifier", result.stderr)

    def test_git_sha_is_not_treated_as_a_secret(self) -> None:
        sha = b"commit 4cf37e44a962aec29c4e12a31840ccaa823962c5 pushed"
        result = self.run_cli("capture", "--file", "-", data=sha)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual([], compactation.detect_secrets(sha))

    def test_placeholder_assignments_are_not_refused(self) -> None:
        for payload in (
            b"token=disabled\n",
            b"token=placeholder\n",
            b"password=changeme\n",
            b"secret=REDACTED\n",
            b'api_key="YOUR_API_KEY_HERE"\n',
        ):
            with self.subTest(payload=payload):
                result = self.run_cli("capture", "--file", "-", data=payload)
                self.assertEqual(result.returncode, 0, result.stderr.decode())

    def test_secret_key_assignment_variants_are_detected(self) -> None:
        value = b"abcdefghijklmnop"
        for key in (
            b"secret_key", b"secretkey", b"secret-key", b"my_secret",
            b"token_key", b"password2", b"passwd2", b"aws_secret_access_key",
        ):
            with self.subTest(key=key):
                self.assertTrue(compactation.detect_secrets(key + b"=" + value))
        quoted = b'{"secret_key": "abcdefghijklmnop"}'
        self.assertTrue(compactation.detect_secrets(quoted))
        aws = b"aws_secret_access_key=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        self.assertIn("aws_secret_key", compactation.detect_secrets(aws))

    def test_catastrophic_redaction_patterns_are_rejected(self) -> None:
        for pattern in ("((a+))+$", "(a|a)+$", "a+a+", "(.*)(.*)"):
            with self.subTest(pattern=pattern):
                self.assertFalse(compactation.safe_redact_pattern(pattern))

    def test_nested_redaction_patterns_are_rejected(self) -> None:
        for pattern in (
            "(a?a?)+$", "(a??a?)+$", "(a{0,1}a{0,1})+$", "(?:a+)+$",
            "((a|a))+$", "((a|aa))+$", "((a+))+$", "(a|a)+$",
            r"(a+)\1\1$", r"((a+))\1\1$", r"(?P<x>a+)(?P=x)",
            r"(?=(a+))a+", "a{0,100000}", "a{0,}",
        ):
            with self.subTest(pattern=pattern):
                self.assertFalse(compactation.safe_redact_pattern(pattern))
        self._record(b"aaaa\n")
        for pattern in ("(a?a?)+$", "((a|a))+$", r"(a+)\1\1$"):
            with self.subTest(end_to_end=pattern):
                self.policy(redact=[{"pattern": pattern, "replacement": "x"}])
                result = self.run_cli(
                    "project", "--policy", str(self.root / "policy.json")
                )
                self.assertEqual(result.returncode, compactation.EXIT_INPUT)

    def test_benign_redaction_patterns_are_accepted(self) -> None:
        for pattern in (
            "literal", "[A-Za-z0-9_]+", "ghp_[A-Za-z0-9]{20,}", r"foo\d+",
            "(foo|bar)", "a{2,4}b",
        ):
            with self.subTest(pattern=pattern):
                self.assertTrue(compactation.safe_redact_pattern(pattern))

    def test_report_refuses_forged_projection(self) -> None:
        record_id = self._record(b"evidence for report\n")
        projection_path = self._projection_file()
        claims_path = self.root / "claims.json"
        claims_path.write_text("[]", encoding="utf-8")
        projection = json.loads(projection_path.read_text(encoding="utf-8"))
        projection["core"]["coverage"]["captured_bytes"] -= 1
        projection["id"] = compactation.digest(
            compactation.canonical_json(projection["core"])
        )
        projection_path.write_text(json.dumps(projection), encoding="utf-8")
        result = self.run_cli(
            "report", "--projection", str(projection_path), "--claims", str(claims_path)
        )
        self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)
        self.assertNotIn(record_id[:16].encode(), result.stdout)

    def test_projection_rejects_byte_count_mismatch(self) -> None:
        data = b"thirteen bytes"
        record_id = self.capture_bytes(data)
        self.store.append(
            {"id": record_id, "hash": record_id, "bytes": 100, "kind": "log"}
        )
        projection, code = self.project()
        self.assertEqual(code, compactation.EXIT_POLICY)
        self.assertEqual(projection["core"]["unresolved"], [record_id])

    def test_non_object_ledger_event_is_structured(self) -> None:
        self.store.ledger.write_text("[1, 2, 3]\n", encoding="utf-8")
        self.policy()
        result = self.run_cli("project", "--policy", str(self.root / "policy.json"))
        self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_verify_malformed_projection_is_structured(self) -> None:
        path = self.root / "bad-projection.json"
        path.write_text("[1, 2, 3]", encoding="utf-8")
        result = self.run_cli("verify", "--projection", str(path))
        self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)
        self.assertFalse(json.loads(result.stdout)["pass"])

    def test_verify_malformed_records_list_is_structured(self) -> None:
        record_id = self._record(b"malformed records evidence\n")
        projection = json.loads(self._projection_file().read_text(encoding="utf-8"))
        projection["core"]["records"] = [1]
        path = self.root / "bad-records.json"
        path.write_text(json.dumps(projection), encoding="utf-8")
        result = self.run_cli("verify", "--projection", str(path))
        self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)
        self.assertFalse(json.loads(result.stdout)["pass"])

    def test_allow_reason_secrets_are_redacted(self) -> None:
        token = "ghp_abcdefghijklmnopqrstuvwxyz0123456789"
        result = self.run_cli(
            "capture", "--file", "-", "--allow-secrets", "--reason", f"synthetic {token}",
            data=b"clean bytes\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        event = self.store.events()[0]
        self.assertNotIn(token, event["allow_reason"])
        self.assertTrue(event["metadata_secret_flags"])

    def test_model_and_kind_are_scanned_for_secrets(self) -> None:
        result = self.run_cli(
            "capture", "--file", "-", "--model", "sk-abcdefghijklmnopqrstuvwxyz12",
            data=b"clean bytes\n",
        )
        self.assertEqual(result.returncode, compactation.EXIT_REFUSED)

    def test_store_option_is_accepted_after_subcommand(self) -> None:
        result = subprocess.run(
            [sys.executable, str(TOOL), "capture", "--store", str(self.store.root),
             "--file", "-"],
            input=b"store after subcommand\n", stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode())

    def test_boolean_is_rejected_as_integer_policy_value(self) -> None:
        self.policy(max_chars_total=True)
        result = self.run_cli("project", "--policy", str(self.root / "policy.json"))
        self.assertEqual(result.returncode, compactation.EXIT_INPUT)

    def test_total_bounds_record_is_not_a_dedupe_ancestor(self) -> None:
        self._record(b"identical payload\n")
        self._record(b"identical payload\n")
        projection, code = self.project(max_chars_total=1)
        self.assertEqual(code, 0)
        omissions = projection["core"]["omissions"]
        self.assertEqual(sum(o["policy"] == "total_bounds" for o in omissions), 2)
        self.assertFalse(any(o["policy"] == "dedupe" for o in omissions))

    def test_token_count_estimate_matches_bytes_heuristic(self) -> None:
        self.assertEqual(compactation.token_count_estimate(1000), 250)
        self.assertEqual(compactation.token_estimate(b"x" * 1000), 250)



    def _v1_policy_path(self, **overrides: object) -> Path:
        value: dict[str, object] = {
            "schema": "compactation/policy/0.1.0",
            "name": "v1-test",
            "keep_ids": [],
            "drop_kinds": [],
            "redact": [],
            "dedupe": True,
            "priority_kinds": [],
            "recent_first": True,
            "bounds_strategy": "tail",
            "context_fraction": 0.25,
            "bytes_per_token": 4,
        }
        value.update(overrides)
        path = self.root / "v1-policy.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def _project_v1(self, policy_path: Path, *extra: str) -> tuple[dict, int]:
        result = self.run_cli(
            "project", "--policy", str(policy_path), "--model", "model-a", *extra
        )
        return json.loads(result.stdout), result.returncode

    def test_skill_bundles_matching_cli_and_valid_policy(self) -> None:
        bundled = ROOT / "skills" / "compactation" / "compactation.py"
        self.assertEqual(bundled.read_bytes(), TOOL.read_bytes())
        policy = compactation.validate_policy(
            json.loads((ROOT / "skills/compactation/default-policy.json").read_text())
        )
        self.assertEqual(policy["schema"], "compactation/policy/0.1.0")

    def test_report_display_respects_redaction_policy(self) -> None:
        secret_like = b"DEMO_TOKEN_supersecret99"
        rid = self._record(b"token value is " + secret_like + b" in config\n")
        policy_path = self._v1_policy_path(
            redact=[{"pattern": "DEMO_TOKEN_[A-Za-z0-9]+", "replacement": "[REDACTED]"}]
        )
        projection, code = self._project_v1(policy_path)
        self.assertEqual(code, 0)
        self.assertNotIn(secret_like.decode(), projection["core"]["records"][0]["excerpt"])
        ppath = self.root / "proj.json"
        ppath.write_text(json.dumps(projection), encoding="utf-8")
        cpath = self.root / "claims.json"
        cpath.write_text(json.dumps([{"claim": "token configured", "record_ids": [rid]}]))
        result = self.run_cli("report", "--projection", str(ppath), "--claims", str(cpath))
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertNotIn(secret_like, result.stdout)
        self.assertIn(b"[REDACTED]", result.stdout)
        self.assertIn(b"display redacted by policy", result.stdout)

    def test_report_byte_ranges_reach_past_500_bytes(self) -> None:
        data = b"x" * 600 + b"PROOF: null pointer in parse_header\n" + b"y" * 2000
        rid = self._record(data)
        projection, _ = self._project_v1(self._v1_policy_path())
        ppath = self.root / "proj.json"
        ppath.write_text(json.dumps(projection), encoding="utf-8")
        cpath = self.root / "claims.json"
        cpath.write_text(json.dumps([{
            "claim": "null pointer proven",
            "record_ids": [rid],
            "byte_ranges": {rid: [590, 640]},
        }]))
        result = self.run_cli("report", "--projection", str(ppath), "--claims", str(cpath))
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertIn(b"PROOF: null pointer in parse_header", result.stdout)
        self.assertIn(b"hash-verified", result.stdout.lower())

    def test_report_can_cite_record_omitted_from_projection(self) -> None:
        drop_data = b"metric payload that was dropped from active context\n"
        drop_id = self._record(drop_data, kind="metric")
        keep_id = self._record(b"kept log evidence\n", kind="log")
        projection, code = self._project_v1(
            self._v1_policy_path(drop_kinds=["metric"])
        )
        self.assertEqual(code, 0)
        projected_ids = {r["id"] for r in projection["core"]["records"]}
        self.assertNotIn(drop_id, projected_ids)
        self.assertIn(keep_id, projected_ids)
        ppath = self.root / "proj.json"
        ppath.write_text(json.dumps(projection), encoding="utf-8")
        cpath = self.root / "claims.json"
        cpath.write_text(json.dumps([{
            "claim": "metric was captured", "record_ids": [drop_id]
        }]))
        result = self.run_cli("report", "--projection", str(ppath), "--claims", str(cpath))
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertIn(b"metric payload that was dropped", result.stdout)

    def test_derived_summaries_cannot_back_claims_alone(self) -> None:
        captured = self.run_cli(
            "capture", "--kind", "summary", "--model", "model-a",
            "--file", "-", data=b"my own summary of the run\n"
        )
        self.assertEqual(captured.returncode, 0)
        summary_id = json.loads(captured.stdout)["id"]
        flagged = self.run_cli(
            "capture", "--kind", "note", "--derived", "--model", "model-a",
            "--file", "-", data=b"derived note bytes\n"
        )
        flagged_id = json.loads(flagged.stdout)["id"]
        primary_id = self._record(b"primary log evidence\n")

        projection, code = self._project_v1(self._v1_policy_path())
        self.assertEqual(code, 0)
        ppath = self.root / "proj.json"
        ppath.write_text(json.dumps(projection), encoding="utf-8")
        cpath = self.root / "claims.json"
        cpath.write_text(json.dumps([
            {"claim": "summary-only claim", "record_ids": [summary_id]},
            {"claim": "flagged-derived-only claim", "record_ids": [flagged_id]},
            {"claim": "mixed claim", "record_ids": [summary_id, primary_id]},
        ]))
        result = self.run_cli("report", "--projection", str(ppath), "--claims", str(cpath))
        self.assertEqual(result.returncode, compactation.EXIT_POLICY)
        out = result.stdout.decode()
        self.assertIn("summary-only claim - only derived/summary", out)
        self.assertIn("flagged-derived-only claim - only derived/summary", out)
        self.assertIn("mixed claim -> cited", out)

    def test_legacy_ledger_summary_kind_without_derived_key_is_derived(self) -> None:
        summary_id = self._record(b"legacy summary bytes\n", kind="summary")
        self._record(b"real evidence bytes\n", kind="log")
        projection, _ = self._project_v1(self._v1_policy_path())
        ppath = self.root / "proj.json"
        ppath.write_text(json.dumps(projection), encoding="utf-8")
        cpath = self.root / "claims.json"
        cpath.write_text(json.dumps([{"claim": "legacy summary claim", "record_ids": [summary_id]}]))
        result = self.run_cli("report", "--projection", str(ppath), "--claims", str(cpath))
        self.assertEqual(result.returncode, compactation.EXIT_POLICY)

    def test_context_state_events_logged_and_not_evidence(self) -> None:
        data = b"ordinary log line\n"
        rid = self._record(data)
        logged = self.run_cli(
            "context", "--event", "provider_compaction",
            "--model", "model-a", "--note", "window summarized"
        )
        self.assertEqual(logged.returncode, 0, logged.stderr.decode())
        ctx_id = json.loads(logged.stdout)["id"]

        projection, code = self._project_v1(self._v1_policy_path())
        self.assertEqual(code, 0)
        core = projection["core"]
        self.assertEqual(core["coverage"]["captured_bytes"], len(data))
        self.assertEqual(core["coverage"]["balanced"], True)
        ppath = self.root / "proj.json"
        ppath.write_text(json.dumps(projection), encoding="utf-8")
        verified = self.run_cli("verify", "--projection", str(ppath))
        self.assertEqual(verified.returncode, 0)
        ledger_out = self.run_cli("ledger").stdout.decode()
        self.assertIn(ctx_id, ledger_out)

        cpath = self.root / "claims.json"
        cpath.write_text(json.dumps([{"claim": "context event claim", "record_ids": [ctx_id]}]))
        report = self.run_cli("report", "--projection", str(ppath), "--claims", str(cpath))
        self.assertEqual(report.returncode, compactation.EXIT_POLICY)

    def test_keep_ids_pinned_bypasses_budget_truncation_but_redacts(self) -> None:
        pinned_data = b"PIN " + b"A" * 500 + b" SECRETVAL_abcdefgh tail\n"
        pinned_id = self._record(pinned_data, kind="log")
        other_id = self._record(b"other record " * 50, kind="metric")
        policy_path = self._v1_policy_path(
            keep_ids=[pinned_id],
            drop_kinds=["metric"],
            max_chars_per_record=20,
            max_tokens_total=10,
            redact=[{"pattern": "SECRETVAL_[a-z]+", "replacement": "[X]"}],
        )
        projection, code = self._project_v1(policy_path)
        self.assertEqual(code, 0)
        core = projection["core"]
        pinned_rec = next(r for r in core["records"] if r["id"] == pinned_id)
        self.assertNotIn("SECRETVAL", pinned_rec["excerpt"])
        self.assertIn("[X] tail", pinned_rec["excerpt"])
        self.assertTrue(core["coverage"]["balanced"])
        self.assertIn(pinned_id, core["id_accounting"]["partially_omitted_ids"])
        self.assertFalse(any(o["policy"] in ("bounds", "total_bounds") and pinned_id in o["ids"] for o in core["omissions"]))
        self.assertEqual(other_id, next(iter(core["id_accounting"]["fully_omitted_ids"])))
        self.assertEqual(core["exit_reason"], "green")

        second_store = compactation.Store(self.root / "solo-store")
        second_store.init()
        solo_store_obj = self.store
        self.store = second_store
        try:
            self._record(b"other record " * 50, kind="metric")
            self.store.put_object(pinned_data)
            self.store.append({"id": pinned_id, "hash": pinned_id, "bytes": len(pinned_data), "kind": "log"})
            self.store.append({"id": other_id, "hash": other_id, "bytes": len(b"other record " * 50), "kind": "log"})
            unpinned_budget = self._v1_policy_path(
                keep_ids=[], drop_kinds=[], max_chars_per_record=4000, max_tokens_total=10
            )
            partial, _ = self._project_v1(unpinned_budget)
            self.assertIn(pinned_id, partial["core"]["id_accounting"]["fully_omitted_ids"])
            self.assertEqual(partial["core"]["exit_reason"], "budget")
        finally:
            self.store = solo_store_obj

    def test_priority_kinds_and_recent_first_ordering(self) -> None:
        log1 = self._record(b"log message one\n", kind="log")
        err = self._record(b"error message\n", kind="error")
        log2 = self._record(b"log message two\n", kind="log")
        met = self._record(b"metric message\n", kind="metric")

        recent, _ = self._project_v1(self._v1_policy_path(priority_kinds=["error", "log"]))
        self.assertEqual(
            [r["id"] for r in recent["core"]["records"]], [err, log2, log1, met]
        )
        fifo, _ = self._project_v1(
            self._v1_policy_path(priority_kinds=["error", "log"], recent_first=False)
        )
        self.assertEqual(
            [r["id"] for r in fifo["core"]["records"]], [err, log1, log2, met]
        )

    def test_tail_bounds_keep_error_at_end_and_budget_exit(self) -> None:
        data = ("STARTUP-BANNER " + "z" * 300 + "\nFATAL: root cause at end\n").encode()
        self._record(data)
        projection, code = self._project_v1(
            self._v1_policy_path(max_chars_per_record=28, bounds_strategy="tail")
        )
        self.assertEqual(code, 0)
        core = projection["core"]
        self.assertEqual(core["exit_reason"], "budget")
        rec = core["records"][0]
        self.assertIn("FATAL: root cause", rec["excerpt"])
        self.assertNotIn("STARTUP-BANNER", rec["excerpt"])
        self.assertGreater(rec["span"]["start"], 0)
        self.assertEqual(rec["span"]["end"] - rec["span"]["start"], len(rec["excerpt"].encode()))
        self.assertTrue(core["coverage"]["balanced"])

    def test_token_budget_caps_unpinned_bytes_and_names_estimator(self) -> None:
        self._record(b"q" * 5000, kind="log")
        projection, code = self._project_v1(
            self._v1_policy_path(max_tokens_total=100, bytes_per_token=4, max_chars_per_record=4000)
        )
        self.assertEqual(code, 0)
        core = projection["core"]
        self.assertEqual(core["estimator"], "utf8_bytes_over_4")
        self.assertEqual(core["strategy"]["budget_bytes"], 400)
        self.assertEqual(core["token_estimate"]["after"], 100)
        self.assertTrue(core["coverage"]["balanced"])

        sized, _ = self._project_v1(
            self._v1_policy_path(bytes_per_token=2), "--context-budget", "200k"
        )
        self.assertEqual(sized["core"]["context_budget"], "200k")
        self.assertEqual(sized["core"]["strategy"]["budget_tokens"], 50000)
        self.assertEqual(sized["core"]["strategy"]["budget_bytes"], 100000)
        self.assertEqual(sized["core"]["estimator"], "utf8_bytes_over_2")

    def test_id_accounting_partition_disjoint_and_verified(self) -> None:
        full = self._record(b"small full record\n", kind="p1")
        partial = self._record(b"P" * 500, kind="p2")
        dropped = self._record(b"drop me\n", kind="metric")
        skipped = self._record(b"S" * 2000, kind="other")
        projection, code = self._project_v1(
            self._v1_policy_path(
                priority_kinds=["p1", "p2", "other"],
                drop_kinds=["metric"], max_chars_per_record=100, max_tokens_total=35
            )
        )
        self.assertEqual(code, 0)
        acc = projection["core"]["id_accounting"]
        only, part, full_omit = (
            set(acc["referenced_only_ids"]),
            set(acc["partially_omitted_ids"]),
            set(acc["fully_omitted_ids"]),
        )
        self.assertFalse(only & part or only & full_omit or part & full_omit)
        self.assertEqual(only | part | full_omit, {full, partial, dropped, skipped})
        self.assertEqual(part, {partial})
        self.assertIn(full, only)
        self.assertIn(dropped, full_omit)
        self.assertIn(skipped, full_omit)

        ppath = self.root / "proj.json"
        acc["referenced_only_ids"] = sorted(only | {dropped})
        projection["id"] = compactation.digest(compactation.canonical_json(projection["core"]))
        ppath.write_text(json.dumps(projection))
        bad = self.run_cli("verify", "--projection", str(ppath))
        self.assertEqual(bad.returncode, compactation.EXIT_INTEGRITY)

    def test_model_declared_and_expect_model_enforced(self) -> None:
        self._record(b"evidence for model checks\n")
        policy_path = self._v1_policy_path()
        unnamed = self.run_cli("project", "--policy", str(policy_path))
        self.assertEqual(unnamed.returncode, 0)
        upath = self.root / "unnamed.json"
        upath.write_text(unnamed.stdout.decode())
        uverify = self.run_cli("verify", "--projection", str(upath))
        self.assertEqual(uverify.returncode, compactation.EXIT_INTEGRITY)
        self.assertFalse(json.loads(uverify.stdout)["pass"])

        projection, _ = self._project_v1(policy_path)
        ppath = self.root / "proj-a.json"
        ppath.write_text(json.dumps(projection))
        good = self.run_cli("verify", "--projection", str(ppath), "--expect-model", "model-a")
        self.assertEqual(good.returncode, 0)
        bad = self.run_cli("verify", "--projection", str(ppath), "--expect-model", "model-b")
        self.assertEqual(bad.returncode, compactation.EXIT_INTEGRITY)

        cpath = self.root / "claims.json"
        cpath.write_text("[]")
        rbad = self.run_cli(
            "report", "--projection", str(ppath), "--claims", str(cpath),
            "--expect-model", "model-b",
        )
        self.assertEqual(rbad.returncode, compactation.EXIT_POLICY)
        rg = self.run_cli(
            "report", "--projection", str(ppath), "--claims", str(cpath),
            "--expect-model", "model-a",
        )
        self.assertEqual(rg.returncode, 0)

    def test_retrieve_byte_ranges_and_tamper_rejection(self) -> None:
        data = b"0123456789abcdef"
        rid = self._record(data)
        out = self.run_cli("retrieve", "--id", rid, "--start-byte", "4", "--end-byte", "10")
        self.assertEqual(out.returncode, 0)
        self.assertEqual(out.stdout, b"456789")

        dest = self.root / "slice.bin"
        out_file = self.run_cli(
            "retrieve", "--id", rid, "--start-byte", "4", "--end-byte", "10", "--out", str(dest)
        )
        self.assertEqual(out_file.returncode, 0)
        self.assertEqual(dest.read_bytes(), b"456789")
        self.assertEqual(json.loads(out_file.stdout)["range"], [4, 10])

        for start, end in (("-1", "4"), ("5", "5"), ("5", "4"), ("0", "99")):
            bad = self.run_cli(
                "retrieve", "--id", rid, "--start-byte", start, "--end-byte", end
            )
            self.assertEqual(bad.returncode, compactation.EXIT_INPUT)

        self.store.object_path(rid).write_bytes(b"tampered bytes!!")
        tampered = self.run_cli(
            "retrieve", "--id", rid, "--start-byte", "0", "--end-byte", "4"
        )
        self.assertEqual(tampered.returncode, compactation.EXIT_INTEGRITY)

    def test_metadata_redaction_keeps_clean_reason_per_field(self) -> None:
        token = "ghp_abcdefghijklmnopqrstuvwxyz0123456789"
        result = self.run_cli(
            "capture", "--file", "-", "--note", token,
            "--allow-secrets", "--reason", "approved fixture SEC-42",
            data=b"clean metadata fixture\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        event = self.store.events()[-1]
        self.assertNotIn(token, event["note"])
        self.assertEqual(event["allow_reason"], "approved fixture SEC-42")

    def test_legacy_v002_policy_projection_verifies(self) -> None:
        self._record(b"legacy v0.0.2 evidence\n")
        policy = {
            "schema": "compactation/policy/0.0.2",
            "name": "legacy-002",
            "keep_ids": [],
            "drop_kinds": [],
            "redact": [],
            "dedupe": True,
            "max_chars_per_record": 4000,
            "max_chars_total": 20000,
        }
        path = self.root / "legacy002.json"
        path.write_text(json.dumps(policy))
        projection, code = self._project_v1(path)
        self.assertEqual(code, 0)
        ppath = self.root / "legacy-proj.json"
        ppath.write_text(json.dumps(projection))
        verified = self.run_cli("verify", "--projection", str(ppath))
        self.assertEqual(verified.returncode, 0)
        self.assertTrue(json.loads(verified.stdout)["pass"])

    def test_canonical_output_template_matches_across_documents(self) -> None:
        import re as _re

        def block(path: Path) -> str:
            text = path.read_text(encoding="utf-8")
            match = _re.search(r"```markdown\n(## Compactation - .*?\n)```", text, _re.S)
            self.assertIsNotNone(match, str(path))
            return match.group(1)

        canonical = block(ROOT / "COMPACTATION.md")
        self.assertEqual(block(ROOT / "skills/compactation/SKILL.md"), canonical)
        self.assertEqual(block(ROOT / "skills/compactation/default-protocol.md"), canonical)
        skill = (ROOT / "skills/compactation/SKILL.md").read_text()
        self.assertNotIn("assistant-model-sonnet", skill)
        self.assertIn("default-protocol.md", skill)
        self.assertIn("default-policy.json", skill)



    def test_report_masks_matches_before_slicing_default_boundary(self) -> None:
        data = b"x" * 8182 + b"token=" + b"A" * 20 + b"\n"
        rid = self._record(data)
        policy_path = self._v1_policy_path(
            redact=[{"pattern": "token=[A-Za-z0-9]{20}", "replacement": "[R]"}],
            max_chars_per_record=10000,
        )
        projection, code = self._project_v1(policy_path)
        self.assertEqual(code, 0)
        ppath = self.root / "proj.json"
        ppath.write_text(json.dumps(projection))
        cpath = self.root / "claims.json"
        cpath.write_text(json.dumps([{"claim": "config token present", "record_ids": [rid]}]))
        result = self.run_cli("report", "--projection", str(ppath), "--claims", str(cpath))
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertNotIn(b"token=AAAA", result.stdout)
        self.assertNotIn(b"AAAAAAAA", result.stdout)
        self.assertIn(b"[REDACTED]", result.stdout)
        self.assertIn(b"display redacted by policy", result.stdout)

    def test_report_byte_ranges_mid_token_masked(self) -> None:
        data = b"x" * 8182 + b"token=" + b"A" * 20 + b"y" * 100 + b"\n"
        rid = self._record(data)
        policy_path = self._v1_policy_path(
            redact=[{"pattern": "token=[A-Za-z0-9]{20}", "replacement": "[R]"}],
        )
        projection, _ = self._project_v1(policy_path)
        ppath = self.root / "proj.json"
        ppath.write_text(json.dumps(projection))
        cpath = self.root / "claims.json"
        cpath.write_text(json.dumps([
            {"claim": "mid token range", "record_ids": [rid], "byte_ranges": {rid: [8185, 8200]}},
            {"claim": "clean range", "record_ids": [rid], "byte_ranges": {rid: [0, 20]}},
        ]))
        result = self.run_cli("report", "--projection", str(ppath), "--claims", str(cpath))
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertNotIn(b"AAAA", result.stdout)
        self.assertIn(b"[REDACTED]", result.stdout)
        self.assertIn(b"x" * 20, result.stdout)
        self.assertEqual(result.stdout.count(b"display redacted by policy"), 1)

    def test_capture_cross_field_metadata_secret_redacted_on_allow(self) -> None:
        val = "AbCdEfGhIjKlMnOpQrStUvWxYz012345"
        first = self.run_cli(
            "capture", "--file", "-", "--note", "secret_key=", "--reason", val,
            "--allow-secrets", data=b"cross field body one",
        )
        self.assertEqual(first.returncode, 0, first.stderr.decode())
        e1 = self.store.events()[-1]
        self.assertEqual(e1["note"], compactation.REDACTED_METADATA)
        self.assertEqual(e1["allow_reason"], compactation.REDACTED_METADATA)
        self.assertTrue(e1["metadata_secret_flags"])

        second = self.run_cli(
            "capture", "--file", "-", "--kind", "secret_key=", "--model", val,
            "--allow-secrets", "--reason", "clean operator reason", data=b"cross field body two",
        )
        self.assertEqual(second.returncode, 0, second.stderr.decode())
        e2 = self.store.events()[-1]
        self.assertEqual(e2["kind"], compactation.REDACTED_METADATA)
        self.assertEqual(e2["model"], compactation.REDACTED_METADATA)
        self.assertEqual(e2["allow_reason"], "clean operator reason")
        self.assertNotIn(val, self.store.ledger.read_text())

    def test_ledger_rejects_non_string_kind_structurally(self) -> None:
        rid = self._record(b"kind check\n")
        self.store.append({"id": rid, "hash": rid, "bytes": 11, "kind": ["list"]})
        result = self.run_cli("project", "--policy", str(self._v1_policy_path()))
        self.assertEqual(result.returncode, compactation.EXIT_INTEGRITY)
        self.assertIn(b"non-string kind", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_context_events_have_unique_ids_rapid_calls(self) -> None:
        ids = set()
        for _ in range(6):
            result = self.run_cli("context", "--event", "provider_compaction", "--model", "m1", "--note", "same")
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            ids.add(json.loads(result.stdout)["id"])
        self.assertEqual(len(ids), 6)
        ledger_ids = [e["id"] for e in self.store.events()]
        self.assertEqual(len(ledger_ids), 6)
        self.assertEqual(len(set(ledger_ids)), 6)

    def test_policy_requires_string_redact_fields_and_keep_ids(self) -> None:
        for bad_rule in ({"pattern": 123, "replacement": "x"}, {"pattern": "x", "replacement": ["x"]}):
            with self.subTest(rule=bad_rule):
                with self.assertRaises(compactation.CompactationError):
                    compactation.validate_policy({
                        "schema": "compactation/policy/0.1.0", "redact": [bad_rule]
                    })
        with self.assertRaises(compactation.CompactationError):
            compactation.validate_policy({"schema": "compactation/policy/0.1.0", "keep_ids": [123]})


if __name__ == "__main__":
    unittest.main()
