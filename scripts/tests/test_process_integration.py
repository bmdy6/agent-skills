"""Exercise the actual wrapper process with disposable, deterministic model CLIs."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class ProcessTests(unittest.TestCase):
    def run_review(self, gemini, grok, env=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(Path(__file__).parents[1] / 'cross-review', root / 'cross-review')
            for name, text in [('agy-ask', gemini), ('grok-ask', grok)]:
                script = root / name
                script.write_text('#!/bin/sh\n' + text + '\n')
                script.chmod(0o755)
            return subprocess.run([__import__('sys').executable, str(root / 'cross-review'), tmp, 'public diff'],
                                  capture_output=True, text=True, timeout=5, env=dict(os.environ, **(env or {})))

    def test_real_process_json_merge_and_argument_boundary(self):
        p = self.run_review("test \"$2\" = 'public diff' || exit 2\nprintf '%s\\n' 'prose [notes]' '{\"findings\":[]}'",
                            "printf '%s\\n' '```json' '{\"findings\":[],\"resolved\":[]}' '```'")
        self.assertEqual((p.returncode,json.loads(p.stdout)),(0,{'findings':[],'resolved':[]}))

    def test_nonzero_grok_is_optional(self):
        p = self.run_review("printf '%s' '{\"findings\":[]}'", "echo grok_rate_limited:quota >&2; exit 1")
        self.assertEqual(p.returncode,0)
        self.assertEqual(json.loads(p.stdout),{'findings':[],'resolved':[]})
        self.assertEqual(p.stderr,'grok_skipped:grok_rate_limited\n')

    def test_ambiguous_gemini_is_closed(self):
        p = self.run_review("printf '%s' '{\"findings\":[]}{\"findings\":[]}'", 'exit 0')
        self.assertEqual((p.returncode,p.stdout),(1,''))

    def test_grok_deadline_does_not_consume_outer_budget(self):
        p = self.run_review("printf '%s' '{\"findings\":[]}'", 'exec sleep 30', {'GROK_ASK_TIMEOUT':'2'})
        self.assertEqual(p.returncode,0)
        self.assertIn('grok_skipped:grok_timeout',p.stderr)


if __name__ == '__main__':
    unittest.main()
