#!/usr/bin/env python3
"""Deterministic self-tests for the medical record insurance selfcheck skill."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import build_findings  # noqa: E402


class SkillSelfTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.temp_dir = Path(self.temp.name)
        self.findings = json.loads((SKILL_DIR / "examples" / "synthetic_findings.json").read_text(encoding="utf-8"))
        self.evidence = json.loads((SKILL_DIR / "examples" / "synthetic_evidence.json").read_text(encoding="utf-8"))

    def tearDown(self):
        self.temp.cleanup()

    def test_synthetic_build(self):
        output = self.temp_dir / "out"
        result = subprocess.run(
            [sys.executable, str(SKILL_DIR / "scripts" / "build_findings.py"),
             "--input", str(SKILL_DIR / "examples" / "synthetic_findings.json"),
             "--evidence", str(SKILL_DIR / "examples" / "synthetic_evidence.json"),
             "--output-dir", str(output)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with (output / "问题清单.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 6)
        self.assertTrue((output / "整改台账.csv").exists())
        self.assertTrue((output / "自查报告.md").exists())
        validated = json.loads((output / "findings_validated.json").read_text(encoding="utf-8"))
        self.assertEqual(validated[0]["severity"], "HIGH")

    def test_banned_phrase_rejected(self):
        bad = json.loads(json.dumps(self.findings))
        bad[0]["rectification_advice"] = "建议倒签病历时间"
        errors = build_findings.validate(bad)
        self.assertTrue(any("越界" in error for error in errors))

    def test_missing_evidence_rejected(self):
        errors = build_findings.validate(self.findings, {"E001"})
        self.assertTrue(any("证据ID不存在" in error for error in errors))

    def test_manifest_hashes_files(self):
        source = self.temp_dir / "首次病程记录.txt"
        source.write_text("合成测试", encoding="utf-8")
        output = self.temp_dir / "manifest"
        result = subprocess.run(
            [sys.executable, str(SKILL_DIR / "scripts" / "intake_manifest.py"),
             "--case-id", "TEST-001", "--output", str(output), str(source)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        manifest = json.loads((output / "case_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["case_id"], "TEST-001")
        self.assertEqual(len(manifest["files"]), 1)
        self.assertEqual(len(manifest["files"][0]["sha256"]), 64)

    def test_manifest_without_policy_log(self):
        source = self.temp_dir / "出院记录.txt"
        source.write_text("合成测试", encoding="utf-8")
        output = self.temp_dir / "manifest_no_policy"
        result = subprocess.run(
            [sys.executable, str(SKILL_DIR / "scripts" / "intake_manifest.py"),
             "--case-id", "TEST-002", "--output", str(output), str(source)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        manifest = json.loads((output / "case_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["policy_snapshot"]["status"], "NOT_CONFIGURED")

    def test_policy_scan(self):
        sample_kb = SKILL_DIR / "examples" / "sample_knowledge_base"
        output = self.temp_dir / "policy.json"
        result = subprocess.run(
            [sys.executable, str(SKILL_DIR / "scripts" / "policy_scan.py"),
             "--knowledge-base", str(sample_kb),
             "--keywords", "病历,DIP,收费", "--output", str(output)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        policy = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(policy["application_status"], "PENDING_MANUAL_REVIEW")

    def test_csv_template_columns(self):
        with (SKILL_DIR / "assets" / "findings_template.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.reader(handle))
        self.assertTrue(rows)
        width = len(rows[0])
        self.assertTrue(all(len(row) == width for row in rows), [len(row) for row in rows])


if __name__ == "__main__":
    unittest.main(verbosity=2)
