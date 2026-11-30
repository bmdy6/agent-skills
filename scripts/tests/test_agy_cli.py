import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).parents[1] / 'agy-ask'


class AgyCLI(unittest.TestCase):
    def run_fake(self, events, *, code=0, stderr='', args=('--no-tools',), env=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = root / 'agy'
            fake.write_text('#!/usr/bin/env python3\nimport sys,os,json\n'
                            'from pathlib import Path\nimport time\n'
                            'Path(os.environ["CAPTURE"]).write_text(json.dumps({"args":sys.argv[1:],"cwd":os.getcwd(),"pid":os.getpid()}))\n'
                            'time.sleep(float(os.environ.get("FAKE_DELAY","0")))\n'
                            f'print({(json.dumps(events) if isinstance(events, dict) else events)!r})\n'
                            f'print({stderr!r}, file=sys.stderr)\n'
                            f'sys.exit({code})\n')
            fake.chmod(0o755)
            bridge = root / 'launchctl'
            bridge.write_text("#!/usr/bin/env python3\nimport os,sys,plistlib,subprocess\nfrom pathlib import Path\n"
                              "p=Path(os.environ['CAPTURE']+'.bridge')\n"
                              "with p.open('a') as f: f.write(sys.argv[1]+'\\n')\n"
                              "if sys.argv[1]=='bootstrap':\n"
                              " if os.environ.get('BOOT_FAIL'): sys.exit(1)\n"
                              " d=plistlib.loads(Path(sys.argv[3]).read_bytes())\n"
                              " subprocess.Popen(d['ProgramArguments'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\n")
            bridge.chmod(0o755)
            capture = root / 'capture'
            e = dict(os.environ, PATH=str(root)+os.pathsep+os.environ['PATH'], SSH_CONNECTION='', CAPTURE=str(capture))
            e.update(env or {})
            p = subprocess.run([str(SCRIPT), *args, tmp, 'public diff'], capture_output=True, text=True, env=e, timeout=8)
            c = json.loads(capture.read_text()) if capture.exists() else {}
            log=Path(str(capture)+'.bridge')
            c['bridge']=log.read_text() if log.exists() else ''
            return p,c

    def test_success_is_only_response_and_isolated(self):
        p, c = self.run_fake({'event':'result','result':{'status':'SUCCESS','response':'{"findings":[]}'}})
        self.assertEqual((p.returncode,p.stdout), (0,'{"findings":[]}\n'))
        self.assertIn('--output-format',c['args'])
        settings=json.loads(c['args'][c['args'].index('--settings')+1])
        self.assertIn('command(*)',settings['permissions']['deny'])
        self.assertIn('read_file(*)',settings['permissions']['deny'])
        self.assertFalse(settings['permissions']['allow'])
        self.assertIn('Do not use any tools', c['args'][-1])
        self.assertFalse(Path(c['cwd']).exists())

    def test_soft_permission_denial_is_nonzero_and_no_stdout(self):
        p,_=self.run_fake({'event':'result','result':{'status':'SUCCESS','response':''}},stderr='jetski: no output produced — a tool required the "command" permission that headless mode cannot prompt for, so it was auto-denied.')
        self.assertEqual((p.returncode,p.stdout),(3,''))
        self.assertIn('agy_permission_denied',p.stderr)

    def test_tool_using_response_is_rejected(self):
        events='\n'.join(json.dumps(x) for x in [
            {'event':'step_update','step_update':{'step_type':'tool','tool_name':'run_command'}},
            {'event':'result','result':{'status':'SUCCESS','response':'{"findings":[]}'}}])
        p,_=self.run_fake(events)
        self.assertEqual((p.returncode,p.stdout),(3,''))
        self.assertIn('agy_tools_forbidden',p.stderr)

    def test_cli_error_has_reason(self):
        p,_=self.run_fake({'event':'result','result':{'status':'ERROR','error':'unknown model','response':''}},code=1)
        self.assertEqual((p.returncode,p.stdout),(5,''))
        self.assertIn('agy_cli_failed',p.stderr)

    def test_empty_response_is_error(self):
        p,_=self.run_fake({'event':'result','result':{'status':'SUCCESS','response':'  '}})
        self.assertEqual((p.returncode,p.stdout),(4,''))
        self.assertIn('agy_empty_output',p.stderr)

    def test_malformed_or_ambiguous_result_is_error(self):
        for events in ['garbage', '\n'.join([json.dumps({'event':'result','result':{'status':'SUCCESS','response':'ok'}})]*2)]:
            with self.subTest(events=events):
                p,_=self.run_fake(events)
                self.assertEqual((p.returncode,p.stdout),(6,''))

    def test_timeout_kills_child_and_cleans_workspace(self):
        p,c=self.run_fake({},env={'FAKE_DELAY':'10','AGY_ASK_TIMEOUT':'2s'})
        self.assertEqual((p.returncode,p.stdout),(124,''))
        self.assertIn('agy_timeout',p.stderr)
        self.assertFalse(Path(c['cwd']).exists())
        with self.assertRaises(ProcessLookupError): os.kill(c['pid'],0)

    def test_permission_failure_in_result_even_with_text(self):
        p,_=self.run_fake({'event':'result','result':{'status':'SUCCESS','response':'partial','error':'tool auto-denied'}})
        self.assertEqual((p.returncode,p.stdout),(3,''))

    def test_bridge_success_and_cleanup(self):
        p,c=self.run_fake({'event':'result','result':{'status':'SUCCESS','response':'ok'}},env={'SSH_CONNECTION':'test'})
        self.assertEqual((p.returncode,p.stdout),(0,'ok\n'))
        self.assertEqual(c['bridge'],'bootstrap\nbootout\n')
        self.assertFalse(Path(c['cwd']).exists())

    def test_bridge_failure_is_reported(self):
        p,c=self.run_fake({},env={'SSH_CONNECTION':'test','BOOT_FAIL':'1'})
        self.assertEqual((p.returncode,p.stdout),(5,''))
        self.assertIn('agy_bridge_failed',p.stderr)
        self.assertEqual(c['bridge'],'bootstrap\nbootout\n')

    def test_regular_consultant_keeps_read_only_interface(self):
        p,c=self.run_fake({'event':'result','result':{'status':'SUCCESS','response':'建议'}},args=(),env={'AGY_ASK_NO_TOOLS':'0'})
        self.assertEqual((p.returncode,p.stdout),(0,'建议\n'))
        self.assertEqual(c['args'][c['args'].index('--mode')+1],'plan')
        settings=json.loads(c['args'][c['args'].index('--settings')+1])
        self.assertIn('command(git diff)',settings['permissions']['allow'])
        self.assertNotIn('deny',settings['permissions'])

    def test_environment_switch(self):
        p,c=self.run_fake({'event':'result','result':{'status':'SUCCESS','response':'ok'}},args=(),env={'AGY_ASK_NO_TOOLS':'1'})
        self.assertEqual(p.returncode,0)
        self.assertIn('Do not use any tools',c['args'][-1])


if __name__=='__main__': unittest.main()
