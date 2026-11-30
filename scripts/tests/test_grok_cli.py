import contextlib
import importlib.machinery
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

loader = importlib.machinery.SourceFileLoader('grok_ask', str(Path(__file__).parents[1] / 'grok-ask'))
spec = importlib.util.spec_from_loader(loader.name, loader)
g = importlib.util.module_from_spec(spec)
loader.exec_module(g)


class GrokTests(unittest.TestCase):
    def invoke(self, stdout='', stderr='', code=0):
        proc = Mock(returncode=code)
        proc.communicate.return_value = stdout, stderr
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as cache, patch.dict(g.os.environ, XDG_CACHE_HOME=cache), \
                patch.object(sys, 'argv', ['grok-ask', '/tmp', 'public task']), \
                patch.object(g.subprocess, 'Popen', return_value=proc), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = g.main()
        return code, out.getvalue(), err.getvalue()

    def test_runtime_writes_result_to_stderr(self):
        self.assertEqual(self.invoke(stderr='[notice] upgrade\n[error] grok_model:Expert\nGROK_ASK_RESULT:{"text":"answer"}\n'),
                         (0, 'answer\n', 'grok_model:Expert\n'))

    def test_runtime_stdout_and_multiline_unicode(self):
        self.assertEqual(self.invoke(stdout='GROK_ASK_RESULT:{"text":"中文\\nline 2"}\n')[:2], (0,'中文\nline 2\n'))

    def test_error_codes_are_preserved_and_stdout_empty(self):
        for reason in ['grok_login_required','grok_rate_limited','grok_page_changed','grok_timeout']:
            with self.subTest(reason=reason):
                code, out, err = self.invoke(stderr='GROK_ASK_ERROR:' + reason + '\n')
                self.assertEqual((code,out),(1,''))
                self.assertTrue(err.startswith(reason+':'))

    def test_success_finishes_and_reuses_only_own_retained_space(self):
        proc = Mock(returncode=0)
        proc.communicate.return_value = ('GROK_ASK_RESULT:{"text":"answer","spaceId":7}\n', '')
        with tempfile.TemporaryDirectory() as cache, patch.dict(g.os.environ, XDG_CACHE_HOME=cache), \
                patch.object(sys, 'argv', ['grok-ask', '/tmp', 'public task']), \
                patch.object(g.subprocess, 'Popen', return_value=proc), \
                patch.object(g.subprocess, 'run', return_value=Mock(returncode=0)) as finish, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(g.main(), 0)
            self.assertIn('taskSpace(7)', finish.call_args.kwargs['input'])
            self.assertEqual(g.main(), 0)
            self.assertIn('"finishedSpaceId": 7', proc.communicate.call_args.args[0])

    def test_invalid_runtime_json_is_page_changed(self):
        code, out, err = self.invoke(stdout='GROK_ASK_RESULT:broken\n')
        self.assertEqual((code,out),(1,''))
        self.assertIn('grok_page_changed',err)

    def test_no_marker_and_nonzero_are_failures(self):
        self.assertEqual(self.invoke(stderr='browser failed',code=1)[:2],(1,''))


if __name__ == '__main__':
    unittest.main()
