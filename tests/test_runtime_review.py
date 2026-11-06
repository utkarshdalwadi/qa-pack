"""Regression cases from an independent runtime and release-gate review."""
import copy
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).parents[1]
SCRIPTS = ROOT / 'skills/qa-session-lead/scripts'
sys.path.insert(0, str(SCRIPTS))
import qa
import records


def profile(root):
    return {'schema_version': 1, 'project': 'Runtime regression', 'root': str(root),
            'build': 'RC5', 'environment': 'staging',
            'rollback': {'verified': True, 'owner': 'tester', 'trigger': 'contract fails', 'mechanism': 'revert'},
            'checks': [{'id': 'API', 'title': 'Declared contract', 'scope': 'api', 'critical': True,
                        'method': 'command', 'oracle': {'type': 'exit_code'},
                        'argv': [sys.executable, '-c', 'pass'], 'tags': ['smoke']}]}


def observation():
    return {'id': 'API', 'outcome': 'pass', 'provenance': 'observed',
            'evidence': [{'kind': 'json', 'ref': 'contract.json', 'redacted': True}]}


class RuntimeReviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.plan = qa.make_plan(profile(self.root), 'smoke', 10)

    def tearDown(self):
        self.tmp.cleanup()

    def test_dangling_execution_cannot_validate_as_v2_or_support_legacy_go(self):
        record = qa.assemble(self.plan, [observation()])
        record['results'][0]['execution_id'] = 'unfinished-source'
        with self.assertRaisesRegex(ValueError, 'execution_id is not declared'):
            records.validate_record(record)
        with self.assertRaisesRegex(ValueError, 'execution_id is not declared'):
            qa.assemble(self.plan, [{**observation(), 'execution_id': 'unfinished-source'}])
        record['schema_version'] = 1
        self.assertIs(record, records.validate_record(record))
        self.assertEqual('HOLD', qa.recommendation(record, 'RC5')[0])

    def test_unsourced_pass_remains_readable_but_cannot_support_go(self):
        record = qa.assemble(self.plan, [observation()])
        record['results'][0].pop('provenance')
        for version in (1, 2):
            record['schema_version'] = version
            records.validate_record(record)
            verdict, reasons = qa.recommendation(record, 'RC5')
            self.assertEqual('HOLD', verdict)
            self.assertTrue(any('provenance' in reason for reason in reasons))

    def test_noncritical_failure_without_severity_needs_triage(self):
        self.plan['checks'].append({**self.plan['checks'][0], 'id': 'OTHER', 'critical': False})
        record = qa.assemble(self.plan, [observation(), {**observation(), 'id': 'OTHER', 'outcome': 'fail'}])
        verdict, reasons = qa.recommendation(record, 'RC5')
        self.assertEqual('HOLD', verdict)
        self.assertTrue(any('severity' in reason for reason in reasons))

    def test_assembly_rejects_source_identity_and_oracle_contradictions(self):
        for field, wrong in [('build', 'RC4'), ('environment', 'other-environment'),
                             ('oracle', 'a different assertion')]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, f'{field} differs'):
                qa.assemble(self.plan, [{**observation(), field: wrong}])
        same = {**observation(), 'build': 'RC5', 'environment': 'staging',
                'oracle': self.plan['checks'][0]['oracle']}
        self.assertEqual('pass', qa.assemble(self.plan, [same])['results'][0]['outcome'])

    def test_imported_result_identity_cannot_contradict_session(self):
        record = qa.assemble(self.plan, [observation()])
        for field, wrong in [('build', 'RC4'), ('environment', 'other-environment')]:
            bad = copy.deepcopy(record)
            bad['results'][0][field] = wrong
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, f'{field} differs'):
                qa.recommendation(bad, 'RC5')

    def test_selected_critical_commands_run_first_stably(self):
        check = self.plan['checks'][0]
        self.plan['checks'] = [{**check, 'id': key, 'critical': critical, 'selected': selected}
                               for key, critical, selected in [('N1', False, True), ('C1', True, True),
                                   ('N2', False, True), ('C2', True, True), ('C3', True, False)]]
        record = qa.execute(self.plan, self.root / 'ordered')
        self.assertEqual(['C1', 'C2', 'N1', 'N2'], [result['id'] for result in record['results']])
        self.assertEqual(['C3'], record['coverage']['not_reached'])

    @unittest.skipUnless(os.name == 'posix', 'POSIX process-group cancellation')
    def test_sigterm_stops_child_process_group_and_preserves_checkpoint(self):
        started = self.root / 'started'
        survivor = self.root / 'survivor'
        descendant = f'from pathlib import Path;import time;time.sleep(0.6);Path({str(survivor)!r}).touch()'
        self.plan['checks'][0]['argv'] = [sys.executable, '-c',
            f'import os,subprocess,sys,time;from pathlib import Path;'
            f'subprocess.Popen([sys.executable,"-c",{descendant!r}]);'
            f'Path({str(started)!r}).write_text(str(os.getpid()));time.sleep(5)']
        source = self.root / 'plan.json'
        source.write_text(json.dumps(self.plan))
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / 'qa.py'), 'run', '--plan', str(source),
                                 '--out', str(self.root / 'run'), '--execute-reviewed'],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 5
            while not started.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(started.exists(), 'command did not start')
            proc.terminate()
            _, stderr = proc.communicate(timeout=3)
            self.assertEqual(128 + signal.SIGTERM, proc.returncode, stderr)
            time.sleep(0.8)
            self.assertFalse(survivor.exists(), 'terminated runner left a descendant alive')
            checkpoint = qa.load_record(self.root / 'run/checkpoints/0000.json')
            self.assertEqual('running', checkpoint['execution_state'])
            self.assertFalse((self.root / 'run/session.json').exists())
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            if started.exists():
                try:
                    os.killpg(int(started.read_text()), signal.SIGKILL)
                except ProcessLookupError:
                    pass


if __name__ == '__main__':
    unittest.main()
