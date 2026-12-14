"""Integration tests on local, generated files and fresh subprocesses."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))

from research_agent_workspace.files import exclusive
from research_agent_workspace.workspace import Workspace


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        local = PROJECT / ".local"
        local.mkdir(exist_ok=True)
        cls.directory = tempfile.TemporaryDirectory(prefix="test-", dir=local)
        cls.addClassCleanup(cls.directory.cleanup)
        cls.area = Path(cls.directory.name)
        cls.app = cls.area / "raws.pyz"
        subprocess.run(
            [sys.executable, "-I", "-B", str(PROJECT / "tools/build.py"), str(cls.app)],
            check=True, cwd=cls.area,
        )

    def setUp(self):
        isolated = tempfile.TemporaryDirectory(prefix="workspace-", dir=self.area)
        self.addCleanup(isolated.cleanup)
        self.root = Path(isolated.name)
        self.call("init")

    def args(self, *args):
        return [sys.executable, "-I", "-B", str(self.app), "--root", str(self.root), *args]

    def call(self, *args, fail=False):
        result = subprocess.run(self.args(*args), cwd=self.area, capture_output=True, text=True, timeout=25)
        self.assertEqual(bool(result.returncode), fail, (args, result.stdout, result.stderr))
        return json.loads(result.stdout) if result.stdout.startswith("{") else result.stderr

    def begin(self, *files, agent="Writer", after=None):
        predecessor = ("--after", after) if after else ()
        return self.call("begin", "--agent", agent, "--goal", "Synthetic task", *predecessor, "--", *files)

    def edit(self, task, content, index=0):
        stage = self.root / task["files"][index]["stage"]
        stage.write_bytes(content)
        return stage

    def publish(self, task, name=None, fail=False):
        return self.call(
            "publish", task["id"], "--agent", task["agent"],
            name or task["files"][0]["path"], fail=fail,
        )

    def finish(self, task, outcome="done", fail=False):
        return self.call(
            "finish", task["id"], "--agent", task["agent"], "--outcome", outcome,
            "--summary", "Synthetic result", "--handoff", "Recheck the fixture.", fail=fail,
        )

    def test_packaged_cli_exit_code_and_uninitialized_root(self):
        fresh = self.root / "new"
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(self.app), "--root", str(fresh), "status"],
            cwd=self.area, capture_output=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertFalse(fresh.exists())
        self.call("publish", "invalid", "--agent", "Writer", "missing", fail=True)

    def test_cross_agent_handoff_resume_and_version_chain(self):
        (self.root / ".raws/context.md").write_text("# Synthetic study\n", encoding="utf-8")
        first = self.begin("report.md")
        self.edit(first, b"draft\r\n")
        v1 = self.publish(first)
        self.finish(first)
        second = self.begin("report.md", agent="Reviewer", after=first["id"])
        context = self.call("resume", second["id"])
        self.assertIn("Synthetic study", context["context"])
        self.assertEqual(context["predecessor"]["handoff"], "Recheck the fixture.")
        self.assertEqual(context["locks"][0]["agent"], "Reviewer")
        self.assertEqual(second["files"][0]["baseline"], v1["after"])
        self.edit(second, b"draft\r\nreviewed\r\n")
        v2 = self.publish(second)
        self.assertEqual(v2["before"], v1["after"])
        self.assertEqual((self.root / v2["preimage"]).read_bytes(), b"draft\r\n")
        self.finish(second)
        self.assertEqual(self.call("locks"), {"locks": []})
        self.assertEqual((self.root / "report.md").read_bytes(), b"draft\r\nreviewed\r\n")

    def test_atomic_claim_between_independent_processes(self):
        options = [self.args("begin", "--agent", a, "--goal", "race", "--", name) for a, name in [
            ("A", "note.md"), ("B", "NOTE.md"),
        ]]
        with (
            subprocess.Popen(options[0], cwd=self.area, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as a,
            subprocess.Popen(options[1], cwd=self.area, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as b
        ):
            out_a, err_a = a.communicate(timeout=25)
            out_b, err_b = b.communicate(timeout=25)
        self.assertEqual(sorted([a.returncode, b.returncode]), [0, 1], (err_a, err_b))
        self.assertIn(b"Locked by", err_a + err_b)
        winner = json.loads(out_a or out_b)
        self.finish(winner, "aborted")
        self.assertEqual(self.call("locks"), {"locks": []})

    def test_multi_path_claim_is_all_or_nothing(self):
        first = self.begin("busy.txt")
        self.call("begin", "--agent", "B", "--goal", "conflict", "--", "free.txt", "busy.txt", fail=True)
        self.assertEqual(len(self.call("locks")["locks"]), 1)
        second = self.begin("free.txt", agent="B")
        self.finish(first, "aborted")
        self.finish(second, "aborted")

    def test_same_length_same_mtime_external_rewrite_is_preserved(self):
        target = self.root / "note.txt"
        target.write_bytes(b"original")
        info = target.stat()
        task = self.begin("note.txt")
        self.edit(task, b"candidate")
        target.write_bytes(b"external")
        os.utime(target, ns=(info.st_atime_ns, info.st_mtime_ns))
        self.assertIn("Conflict", self.publish(task, fail=True))
        self.assertEqual(target.read_bytes(), b"external")
        self.finish(task, fail=True)
        self.assertEqual(len(self.call("locks")["locks"]), 1)
        self.finish(task, "blocked")

    def test_external_create_and_delete_are_preserved(self):
        original = self.root / "old"
        original.touch()
        task = self.begin("old", "new")
        self.edit(task, b"do not restore")
        self.edit(task, b"do not overwrite", index=1)
        original.unlink()
        (self.root / "new").write_bytes(b"external")
        self.publish(task, "old", fail=True)
        self.publish(task, "new", fail=True)
        self.assertFalse(original.exists())
        self.assertEqual((self.root / "new").read_bytes(), b"external")
        self.finish(task, "blocked")

    def test_os_handle_and_office_marker_block_writes(self):
        target = self.root / "synthetic.xlsx"
        target.write_bytes(b"old office fixture")
        marker = self.root / "~$nthetic.xlsx"
        marker.touch()
        self.call("begin", "--agent", "A", "--goal", "marker", "--", target.name, fail=True)
        marker.unlink()
        task = self.begin(target.name)
        self.edit(task, b"new office fixture")
        with exclusive(target):
            self.publish(task, fail=True)
        marker.touch()
        self.publish(task, fail=True)
        marker.unlink()
        event = self.publish(task)
        self.assertEqual((self.root / event["preimage"]).read_bytes(), b"old office fixture")
        self.finish(task)

    def test_wrong_owner_and_duplicate_publish_are_rejected(self):
        task = self.begin("note.txt")
        self.edit(task, b"version")
        self.call("publish", task["id"], "--agent", "B", "note.txt", fail=True)
        self.call("finish", task["id"], "--agent", "B", "--summary", "wrong", fail=True)
        self.publish(task)
        self.publish(task, fail=True)
        self.finish(task)

    def test_recovery_reconciles_prepared_event_after_interruption(self):
        target = self.root / "report.md"
        target.write_bytes(b"before")
        task = self.begin("report.md")
        self.edit(task, b"after")
        with mock.patch.object(Workspace, "_end_publication", side_effect=OSError("injected finalization failure")):
            with self.assertRaises(OSError):
                Workspace(self.root).publish(task["id"], task["agent"], "report.md")
        status = self.call("status", task["id"])["tasks"][0]
        self.assertEqual(status["state"], "review-required")
        publication = status["publications"][0]
        self.assertEqual(target.read_bytes(), b"after")
        self.finish(task, "blocked", fail=True)
        self.call("recover", task["id"], publication["id"], "--agent", "Writer", "--keep", "before", fail=True)
        event = self.call("recover", task["id"], publication["id"], "--agent", "Writer", "--keep", "after")
        self.assertEqual(event["state"], "published")
        self.finish(task)

    def test_independent_review_pins_output_and_rejects_drift(self):
        task = self.begin("figure.svg")
        self.edit(task, b"<svg/>")
        v1 = self.publish(task)
        self.finish(task)
        args = ("review", task["id"], "--verdict", "approved", "--notes", "Synthetic evidence checked")
        self.call(*args, "--reviewer", "writer", fail=True)
        review = self.call(*args, "--reviewer", "Reviewer")
        self.assertEqual(review["files"][0]["version"], v1["after"])
        (self.root / "figure.svg").write_bytes(b"changed")
        self.call(*args, "--reviewer", "Other", fail=True)

    def test_provenance_detects_changed_inputs_and_preserves_history(self):
        raw = self.root / "raw"
        raw.mkdir()
        fixture = raw / "table.csv"
        fixture.write_bytes(b"value\n2\n4\n")
        (self.root / "result.md").write_bytes(b"mean: 3\n")
        self.call("asset", "add", "raw/table.csv", "--kind", "raw", "--access", "synthetic")
        add = ("asset", "add", "result.md", "--kind", "data", "--access", "synthetic",
               "--input", "raw/table.csv", "--method", "Compute arithmetic mean")
        self.call(*add)
        self.assertTrue(self.call("asset", "verify")["ok"])
        fixture.write_bytes(b"value\n8\n4\n")
        self.assertFalse(self.call("asset", "verify", fail=True)["ok"])
        self.call(*add)
        self.assertEqual(len(self.call("asset", "list", "--history")["assets"]), 3)
        self.assertEqual(len(self.call("asset", "list")["assets"]), 2)

    def test_paths_and_reference_protection(self):
        protected = ["../out", "/abs", "C:" + chr(92) + "out", "x/..", "NUL.txt", ".git/config", ".raws/context.md",
                     "raw/table.csv", "a. ", "safe:stream"]
        for path in protected:
            with self.subTest(path=path):
                self.call("begin", "--agent", "A", "--goal", "unsafe", "--", path, fail=True)
        self.assertEqual(self.call("locks"), {"locks": []})

    def test_hardlink_rejected_when_filesystem_can_create_fixture(self):
        regular = self.root / "target.txt"
        regular.touch()
        try:
            os.link(regular, self.root / "alias.txt")
        except (PermissionError, NotImplementedError) as error:
            self.skipTest(f"Hardlink fixture unavailable: {type(error).__name__}")
        self.call("begin", "--agent", "A", "--goal", "linked", "--", "alias.txt", fail=True)
        self.assertEqual(self.call("locks"), {"locks": []})

    def test_external_create_between_prepare_and_install(self):
        task = self.begin("race.txt")
        self.edit(task, b"candidate")
        operation = "rename" if os.name == "nt" else "link"
        install = getattr(os, operation)

        def foreign_writer(source, target):
            target.write_bytes(b"winner")
            install(source, target)

        with mock.patch(f"research_agent_workspace.workspace.os.{operation}", side_effect=foreign_writer):
            with self.assertRaises(FileExistsError):
                Workspace(self.root).publish(task["id"], task["agent"], "race.txt")
        events = self.call("status", task["id"])["tasks"][0]["publications"]
        self.assertEqual(events[0]["state"], "blocked")
        self.assertEqual((self.root / "race.txt").read_bytes(), b"winner")
        self.finish(task, "blocked")

    def test_build_is_reproducible(self):
        second = self.area / "rebuild.pyz"
        subprocess.run([sys.executable, "-I", "-B", str(PROJECT / "tools/build.py"), str(second)], check=True)
        first_sha = hashlib.sha256(self.app.read_bytes()).hexdigest()
        self.assertEqual(hashlib.sha256(second.read_bytes()).hexdigest(), first_sha)


if __name__ == "__main__":
    unittest.main()
