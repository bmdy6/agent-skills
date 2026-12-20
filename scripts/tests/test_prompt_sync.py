import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class SyncTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.script = self.home / "refresh.py"
        shutil.copy(Path(__file__).resolve().parents[1] / "prompt-sync/refresh.py", self.script)
        self.core = self.home / ".codex/AGENTS.md"
        self.core.parent.mkdir()
        self.core.write_text("# 全局工作约定\n## 授权边界\nfirst", encoding="utf8")
        self.cursor = self.home / ".cursor/rules/personal-core.mdc"
        self.cursor.parent.mkdir(parents=True)
        for name in ("pi", "hermes"):
            (self.home / f"{name}-role.md").write_text(name)

    def sync(self, *args):
        return subprocess.run([sys.executable, "-I", str(self.script), *args],
                              env={**os.environ, "HOME": str(self.home)}, capture_output=True).returncode

    def test_refresh(self):
        self.assertEqual(self.sync(), 1)
        self.assertFalse(self.cursor.exists())
        for text in ["first", "second"]:
            self.core.write_text("# 全局工作约定\n## 授权边界\n" + text, encoding="utf8")
            self.assertEqual(self.sync("--apply"), 0)
            self.assertEqual(self.sync(), 0)
            self.assertIn("alwaysApply: true", self.cursor.read_text(encoding="utf8"))
            for f in [self.cursor, self.home / "pi.md", self.home / "hermes.md"]:
                self.assertTrue(f.read_text(encoding="utf8").strip().endswith(text))

    def test_conflict(self):
        self.cursor.write_text("local")
        self.assertNotEqual(self.sync("--apply"), 0)
        self.assertEqual(self.cursor.read_text(), "local")
        self.assertFalse((self.home / "pi.md").exists())
