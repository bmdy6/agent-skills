import json
import runpy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

scripts = Path(__file__).resolve().parents[1]
api = runpy.run_path(str(scripts / "capability-context.py"))
check = runpy.run_path(str(scripts / "capability-check.py"))


class TestCapabilities(unittest.TestCase):
    def test_summary_only(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(api["context"](root), api["CLOSED"])
            (root / "权限.md").write_text("private rules")
            for summary in ("", "Colab", "Nano Banana", "a" * 901):
                (root / "能力库.md").write_text(
                    "private account\n## 启动摘要\n"
                    + summary
                    + "\n## 账户快照\nprivate facts"
                )
                result = api["context"](root)
                self.assertNotIn("private", result)
                if not summary or len(summary) > 900:
                    self.assertEqual(result, api["CLOSED"])
                else:
                    self.assertIn(summary, result)
                    self.assertIn("禁用转让", result)

    def test_change_and_recheck(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)

            def fetch(args, **kwargs):
                Path(args[args.index("-D") + 1]).write_text('ETag: "ABC123"\n')
                Path(args[args.index("-o") + 1]).write_text(
                    "<script>secret</script><p>Gemini</p><p>"
                    + benefit
                    + "</p>"
                    + "<p>"
                    + ("x" * 340)
                    + "</p><p>"
                    + ("y" * 340)
                    + "</p>"
                )
                return SimpleNamespace(stdout="200 700", returncode=0)

            with patch("subprocess.run", side_effect=fetch):
                benefit = "old"
                self.assertEqual(check["check"](root, "feed", "local")[0], "首次基线")
                benefit = "new"
                self.assertEqual(check["check"](root, "feed", "local")[0], "变动待核")
                self.assertEqual((root / "feed.diff").read_text(), "+ new\n- old")
                cache = json.loads((root / "feed.json").read_text())
                self.assertNotIn("secret", cache["lines"])
                self.assertEqual(cache["etag"], '"ABC123"')
                self.assertEqual(check["check"](root, "feed", "local")[0], "未变")
