# PURPOSE: Test file that checks the vocabulary rule for fl-v2: complete needs a full check that exited 0 with strict gates clean.
"""PURPOSE: Prove the complete rule holds and that the gate fails when the definition or the check proof is removed."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOCAB = ROOT / "docs" / "VOCABULARY.md"

CLAUSES = (
    "run on the current code",
    "exited 0",
    "every test passed",
    "strict lint",
    "strict TypeScript",
    "strict Python",
)


def run_check(root: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(
        [sys.executable, str(root / "scripts" / "agents_rules.py"), "--check", "--root", str(root)],
        capture_output=True,
        text=True,
        env=env,
    )


class CompleteVocabularyTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.copy = Path(self._tmp.name) / "fl-v2"
        shutil.copytree(ROOT, self.copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_repository_tree_passes_agents_rules(self) -> None:
        result = run_check(self.copy)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_complete_term_names_source_meaning_and_enforcer(self) -> None:
        text = VOCAB.read_text(encoding="utf-8")
        block = re.search(r"(?ms)^## Term: complete\s*$(.*?)(?=^## |\Z)", text)
        self.assertIsNotNone(block, "docs/VOCABULARY.md must define the term complete")
        body = block.group(1)
        for needle in CLAUSES:
            self.assertIn(needle, body)
        self.assertRegex(body, r"(?m)^- Source:\s*\S")
        self.assertRegex(body, r"(?m)^- Enforced by:\s*\S")

    def test_complete_definition_requires_every_strict_clause(self) -> None:
        for needle in CLAUSES:
            with self.subTest(removed=needle):
                vocab = self.copy / "docs" / "VOCABULARY.md"
                original = vocab.read_text(encoding="utf-8")
                weakened = original.replace(needle, "described elsewhere")
                self.assertNotEqual(weakened, original, "fixture must change the definition")
                vocab.write_text(weakened, encoding="utf-8")
                result = run_check(self.copy)
                self.assertEqual(result.returncode, 1, "a weakened definition must fail the gate")
                self.assertIn("complete-definition", result.stdout)
                vocab.write_text(original, encoding="utf-8")

    def test_missing_complete_term_fails(self) -> None:
        vocab = self.copy / "docs" / "VOCABULARY.md"
        original = vocab.read_text(encoding="utf-8")
        weakened = original.replace("## Term: complete", "## Term: finished")
        self.assertNotEqual(weakened, original, "fixture must remove the term")
        vocab.write_text(weakened, encoding="utf-8")
        result = run_check(self.copy)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no 'complete' term is defined", result.stdout)

    def test_complete_status_claim_needs_the_check_proof(self) -> None:
        readme = self.copy / "README.md"
        original = readme.read_text(encoding="utf-8")
        claim = readme.read_text(encoding="utf-8").replace("**NOT READY.**", "**COMPLETE.**")
        self.assertNotEqual(claim, original, "fixture must change the status claim")
        readme.write_text(claim, encoding="utf-8")
        result = run_check(self.copy)
        self.assertEqual(result.returncode, 1, "a bare complete claim must fail the gate")
        self.assertIn("complete-claim", result.stdout)

        proof = (
            "> **Status, verified 2026-12-31:** **COMPLETE.** The full check ran on the current code, "
            "exited 0, every test passed, strict lint clean, strict TypeScript clean and strict Python clean.\n"
        )
        text = re.sub(r"(?m)^> \*\*Status, verified[^\n]*\n", proof, original)
        readme.write_text(text, encoding="utf-8")
        result = run_check(self.copy)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
