"""Narrow tests for release-scan indicators using deliberately invented strings."""

from pathlib import Path
import re
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from release_check import PATTERNS, PROJECT_IDENTITY, public_name, scan_blob, scan_commit_text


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
        self.assertTrue(public_name("docs/media/logo.svg"))
        self.assertTrue(public_name("docs/media/terminal-demo.svg"))
        self.assertFalse(public_name("docs/media/unreviewed.svg"))
        self.assertFalse(public_name("docs/media/video.gif"))
        self.assertTrue(public_name(".github/ISSUE_TEMPLATE/feature.md"))
        self.assertTrue(public_name(".github/ISSUE_TEMPLATE/trial-feedback.md"))
        self.assertFalse(public_name(".github/ISSUE_TEMPLATE/unreviewed.md"))

    def test_svg_review_checks_elements_attributes_and_decoded_text(self):
        name = "docs/media/logo.svg"
        start = '<svg xmlns="http://www.w3.org/2000/svg">'
        self.assertEqual(scan_blob(name, (start + '<rect x="0"/></svg>').encode(), name), [])
        for fragment in (
            '<script/>', '<text onclick="anything">sample</text>',
            '<rect fill="url(something)"/>', '<rect fill="' + chr(92) + '75rl(reference)"/>',
            '<image href="somewhere"/>',
            '<text>person&#64;example.invalid</text>',
        ):
            with self.subTest(fragment=fragment):
                self.assertTrue(scan_blob(name, (start + fragment + "</svg>").encode(), name))

    def test_commit_audit_redacts_unapproved_identity_and_message_content(self):
        header = f"author {PROJECT_IDENTITY} 123 +0000\ncommitter {PROJECT_IDENTITY} 123 +0000\n\n"
        self.assertEqual(scan_commit_text((header + "Document change").encode(), "commit", {PROJECT_IDENTITY}), [])
        private = "Unapproved <" + "@".join(("person", "example.invalid")) + ">"
        problems = scan_commit_text(header.replace(PROJECT_IDENTITY, private).encode(), "commit", {PROJECT_IDENTITY})
        self.assertEqual(len(problems), 2)
        self.assertTrue(all(private not in finding for finding in problems))
        text = header + "Credential " + "ghp" + "_" + "X" * 30
        self.assertTrue(scan_commit_text(text.encode(), "commit", {PROJECT_IDENTITY}))
