import contextlib
import io
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
from test_cross_review import m


class CLITests(unittest.TestCase):
    def invoke(self, calls):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, 'argv', ['cross-review', '/tmp', 'public diff']), \
                patch.object(m, 'run_model', side_effect=calls) as run, \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = m.main()
            # Neither reviewer sees the supplied directory.
            self.assertNotEqual(run.call_args_list[0].args[1], '/tmp')
        return code, out.getvalue(), err.getvalue(), run

    def test_gemini_failure_is_closed_and_grok_not_called(self):
        code, out, _, run = self.invoke([ValueError('bad JSON')])
        self.assertEqual((code, out, run.call_count), (1, '', 1))

    def test_grok_failure_uses_gemini_and_logs_reason(self):
        code, out, err, _ = self.invoke([{'findings': [], 'resolved': ['a'*64]}, ValueError('grok_login_required')])
        self.assertEqual(code, 0)
        self.assertEqual(m.extract_json(out), {'findings': [], 'resolved': []})
        self.assertEqual(err, 'grok_skipped:grok_login_required\n')

    def test_grok_timeout_is_optional(self):
        code, out, err, _ = self.invoke([{'findings': []}, subprocess.TimeoutExpired('grok', 1)])
        self.assertEqual(code, 0)
        self.assertIn('grok_skipped:grok_timeout', err)

    def test_both_success(self):
        code, out, err, run = self.invoke([{'findings': []}, {'findings': []}])
        self.assertEqual(run.call_args_list[0].kwargs['env']['AGY_ASK_NO_TOOLS'], '1')
        self.assertEqual((code, m.extract_json(out), err), (0, {'findings': [], 'resolved': []}, ''))

    def test_environment_models_are_inherited(self):
        proc = unittest.mock.Mock(returncode=0)
        proc.communicate.return_value = ('{"findings":[]}', '')
        with patch.object(m.subprocess, 'Popen', return_value=proc) as popen:
            self.assertEqual(m.run_model('agy-ask','/tmp','task', 1), {'findings': []})
            self.assertNotIn('env', popen.call_args.kwargs)

    def test_agy_reason_survives_cross_review(self):
        code, out, err, _ = self.invoke([ValueError('agy_permission_denied')])
        self.assertEqual((code, out), (1, ''))
        self.assertEqual(err, 'gemini_or_merge_failed:agy_permission_denied\n')
        proc = unittest.mock.Mock(returncode=3)
        proc.communicate.return_value = ('', 'agy_permission_denied:headless refused')
        with patch.object(m.subprocess, 'Popen', return_value=proc):
            with self.assertRaisesRegex(ValueError, 'agy_permission_denied'):
                m.run_model('agy-ask', '/tmp', 'task', 1)

    def test_nonzero_model_exit_even_with_valid_json_fails(self):
        proc = unittest.mock.Mock(returncode=1)
        proc.communicate.return_value = ('{"findings":[]}', 'grok_rate_limited: quota')
        with patch.object(m.subprocess, 'Popen', return_value=proc):
            with self.assertRaisesRegex(ValueError, 'grok_rate_limited'):
                m.run_model('grok-ask', '/tmp', 'task', 1)


if __name__ == '__main__':
    unittest.main()
