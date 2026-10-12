import json
import os
import signal
import time
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).parents[1]


class CliTest(unittest.TestCase):
    def test_installed_copy_completes_cli_lifecycle(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            installed=root/'installed'
            shutil.copytree(ROOT/'skills/qa-session-lead',installed,ignore=shutil.ignore_patterns('__pycache__'))
            script=installed/'scripts/qa.py'
            def call(*args,code=0):
                result=subprocess.run([sys.executable,str(script),*map(str,args)],cwd=root,text=True,capture_output=True)
                self.assertEqual(code,result.returncode,result.stderr)
                return result
            call('init','--out','starter.json')
            call('discover','--root',root,'--out','inventory.json')
            starter=json.loads((root/'starter.json').read_text())
            starter.update(project='CLI integration',build='RC1',environment='isolated',root=str(root),
                           rollback={'verified':True,'owner':'fixture','trigger':'contract fail','mechanism':'discard state'})
            starter['checks']=[{'id':'API','title':'Declared synthetic contract','scope':'api','critical':True,'method':'command',
                                'oracle':{'type':'exit_code','pass_code':0,'product_fail_codes':[1]},
                                'argv':[sys.executable,'-c','pass'],'tags':['smoke']}]
            (root/'profile.json').write_text(json.dumps(starter))
            call('plan','--profile','profile.json','--out','plan.json')
            call('run','--plan','plan.json','--out','unreviewed',code=2)
            self.assertFalse((root/'unreviewed').exists())
            call('run','--plan','plan.json','--out','run','--execute-reviewed')
            call('validate','run/session.md')
            call('report','run/session.json','--target-build','RC2','--out','report.md')
            self.assertIn('HOLD',(root/'report.md').read_text())
            observations=[{'id':'API','outcome':'pass','provenance':'reported','evidence':[{'kind':'log','ref':'note.md','redacted':True}]}]
            (root/'observations.json').write_text(json.dumps(observations))
            call('assemble','--plan','plan.json','--results','observations.json','--out','assembled.json')
            call('validate','assembled.json')
            call('init','--out','starter.json',code=2)
            result=subprocess.run([sys.executable,str(installed/'scripts/diff_sessions.py'),'run/session.json','assembled.json'],cwd=root,text=True,capture_output=True)
            self.assertEqual(0,result.returncode,result.stderr)
            self.assertIn('Absence is not proof of resolution',result.stdout)


    @unittest.skipUnless(os.name == 'posix', 'POSIX process-group cancellation')
    def test_interrupt_stops_child_and_preserves_incomplete_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            started=root/'started'; orphan=root/'orphan'
            profile={'schema_version':1,'project':'Interrupt fixture','root':str(root),'build':'RC1','environment':'isolated',
                     'checks':[{'id':'API','title':'Bounded synthetic check','scope':'api','critical':True,'method':'command',
                                'oracle':{'type':'exit_code'},'argv':[sys.executable,'-c',
                                f'from pathlib import Path;import time;Path({str(started)!r}).touch();time.sleep(0.5);Path({str(orphan)!r}).touch()'],
                                'tags':['smoke']}]}
            sys.path.insert(0,str(ROOT/'skills/qa-session-lead/scripts'))
            import qa
            plan=qa.make_plan(profile,'smoke',10)
            (root/'plan.json').write_text(json.dumps(plan))
            proc=subprocess.Popen([sys.executable,str(ROOT/'skills/qa-session-lead/scripts/qa.py'),'run','--plan',str(root/'plan.json'),'--out',str(root/'run'),'--execute-reviewed'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                deadline=time.monotonic()+3
                while not started.exists() and time.monotonic()<deadline:
                    time.sleep(0.01)
                self.assertTrue(started.exists())
                proc.send_signal(signal.SIGINT)
                stdout,stderr=proc.communicate(timeout=3)
                self.assertEqual(130,proc.returncode,stderr)
                time.sleep(0.6)
                self.assertFalse(orphan.exists(),'cancelled runner left command alive')
                checkpoint=qa.load_record(root/'run/checkpoints/0000.json')
                self.assertEqual('running',checkpoint['execution_state'])
                self.assertNotEqual('GO',qa.recommendation(checkpoint,'RC1')[0])
            finally:
                if proc.poll() is None:
                    proc.kill();proc.wait()
