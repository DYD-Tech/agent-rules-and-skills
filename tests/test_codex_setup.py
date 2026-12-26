import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import codex_setup as setup


class GlobalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / "codex"
        self.file = self.home / "AGENTS.md"

    def write(self, data):
        self.home.mkdir(exist_ok=True)
        self.file.write_bytes(data)

    def test_first_install_and_repeat(self):
        self.assertEqual(setup.check(self.home)["state"], "missing")
        self.assertFalse(self.home.exists())
        self.assertTrue(setup.check(self.home, "zh-CN", True)["written"])
        raw = self.file.read_bytes()
        self.assertIn("跨项目工作规则", raw.decode())
        self.assertFalse(setup.check(self.home, apply=True)["written"])
        self.assertEqual(raw, self.file.read_bytes())

    def test_personal_content_and_language(self):
        personal = b"\xef\xbb\xbf# Personal\r\nKeep this."
        self.write(personal)
        setup.check(self.home, "en", True)
        self.write(self.file.read_bytes() + b"After\r\n")
        self.assertTrue(setup.check(self.home, "zh-CN", True)["written"])
        data = self.file.read_bytes()
        self.assertTrue(data.startswith(personal))
        self.assertTrue(data.endswith(b"After\r\n"))
        self.assertEqual(data.count(setup.BEGIN.encode()), 1)
        self.assertNotIn(b"\n", data.replace(b"\r\n", b""))

    def test_revision_and_downgrade(self):
        sources = {"en": "# Example\nOld\n"}
        old = setup.plan("Personal", sources, 1, "en")[1]
        sources["en"] = "# Example\nNew\n"
        self.assertEqual(setup.plan(old, sources, 1, None), ("revision_conflict", None))
        state, new = setup.plan(old, sources, 2, None)
        self.assertEqual(state, "update_available")
        self.assertIn("New", new)
        self.assertNotIn("Old", new)
        self.assertEqual(setup.plan(new, sources, 1, None), ("newer_installed", None))

    def test_user_edits_and_broken_markers(self):
        setup.check(self.home, "en", True)
        data = self.file.read_bytes()
        for raw, state in [(data.replace(b"# Cross", b"# Custom"), "locally_modified"),
                           (data + data, "invalid_markers"), (data[:-10], "invalid_markers")]:
            self.write(raw)
            self.assertEqual(setup.check(self.home, "en", True)["state"], state)
            self.assertEqual(raw, self.file.read_bytes())

    def test_override(self):
        self.home.mkdir()
        (self.home / "AGENTS.override.md").write_text("Priority", encoding="utf-8")
        self.assertEqual(setup.check(self.home, "en", True)["state"], "override_active")
        self.assertFalse(self.file.exists())

    def test_manual_copy(self):
        source = (ROOT / "rules/English/global.md").read_bytes()
        self.write(source + b"custom")
        self.assertEqual(setup.check(self.home, "en", True)["state"], "manual_copy")
        self.write(source)
        self.assertEqual(setup.check(self.home, apply=True)["previous_state"], "unmanaged")
        self.assertEqual(self.file.read_bytes().count(b"# Cross-project"), 1)

    def test_write_failure_preserves_user_file(self):
        self.write(b"Personal")
        with patch.object(setup.os, "replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                setup.check(self.home, "en", True)
        self.assertEqual(self.file.read_bytes(), b"Personal")
        self.assertEqual(list(self.home.iterdir()), [self.file])

    def test_cli_tracks_scopes_independently(self):
        def run(*args):
            result = subprocess.run([sys.executable, "-B", str(ROOT / "tools/codex_setup.py"),
                                     "--root", str(self.root), *args],
                                    env=dict(os.environ, CODEX_HOME=str(self.home),
                                             PYTHONIOENCODING="utf-8"), capture_output=True)
            return result.returncode, json.loads(result.stdout)
        code, data = run("--locale", "en", "--apply-global")
        self.assertEqual(code, 1)
        self.assertEqual(data["project"]["local_state"], "no_record")
        self.assertEqual(data["global"]["state"], "current")
        (self.root / "agent-rules-and-skills.lock.json").write_bytes(b"invalid")
        code, data = run()
        self.assertEqual(code, 2)
        self.assertEqual(data["global"]["state"], "current")
        self.assertEqual(data["project"]["local_state"], "error")
