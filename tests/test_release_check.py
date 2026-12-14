"""Narrow tests for release-scan indicators using deliberately invented strings."""

from pathlib import Path
import re
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from release_check import PATTERNS, public_name


class ReleaseCheckTests(unittest.TestCase):
    def test_flags_synthetic_credential_and_personal_path_indicators(self):
        examples = {
            "private key": "-----BEGIN " + "PRIVATE KEY-----",
            "token-shaped text": "ghp" + "_" + "X" * 30,
            "literal credential": "password" + " = '" + "syntheticword" + "'",
            "machine path": "C:" + chr(92) + "Users" + chr(92) + "example" + chr(92) + "report",
            "email address": "person" + "@" + "example.invalid",
        }
        for name, example in examples.items():
            with self.subTest(name=name):
                self.assertRegex(example, re.compile(PATTERNS[name]))

    def test_allows_source_and_refuses_live_workspace_state(self):
        self.assertTrue(public_name("docs/guide.md"))
        self.assertTrue(public_name("src/research_agent_workspace/cli.py"))
        self.assertFalse(public_name(".local/release/application.md"))
        self.assertFalse(public_name(".raws/context.md"))
        self.assertFalse(public_name("examples/paper.docx"))
        self.assertFalse(public_name("docs/.env/snapshot.md"))
