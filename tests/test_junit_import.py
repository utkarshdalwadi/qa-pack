import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/qa-session-lead/scripts'
CLI = SCRIPTS / 'qa.py'


class JunitImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.report = self.root / 'source.xml'
        self.mapping = self.root / 'map.json'
        self.plan = self.root / 'plan.json'
        self.out = self.root / 'handoff'
        ids = ('OK', 'PROBLEM', 'UNKNOWN', 'SKIP', 'ABSENT', 'DUPLICATE', 'FLAKY', 'ERROR')
        checks = [
            {'id': key, 'title': key, 'scope': 'api', 'critical': True, 'selected': True,
             'method': 'external', 'oracle': 'expected response', 'cwd': str(self.root), 'severity_on_fail': 'S3'}
            for key in ids
        ]
        self.plan_data = {'schema_version': 1, 'project': 'sample', 'build': 'demo-v1', 'environment': 'local',
                          'rollback': {'verified': False}, 'root': str(self.root), 'checks': checks,
                          'preset': 'release', 'budget_seconds': 10}
        self.map_data = [
            dict(id=key, classname='demo', name=key, failure_is_product_assertion=key == 'PROBLEM')
            for key in ids
        ]

    def run_import(self, xml, *, build='demo-v1', env='local', success=True, extra_reports=()):
        self.report.write_bytes(xml.encode('utf-8') if isinstance(xml, str) else xml)
        self.mapping.write_text(json.dumps(self.map_data), encoding='utf-8')
        self.plan.write_text(json.dumps(self.plan_data), encoding='utf-8')
        command = [sys.executable, str(CLI), 'import-junit', '--report', str(self.report),
                   '--plan', str(self.plan), '--mapping', str(self.mapping), '--source-build', build,
                   '--source-environment', env, '--out', str(self.out)]
        for extra in extra_reports:
            command.extend(['--report', str(extra)])
        run = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0 if success else 2, run.stdout + run.stderr)
        if success:
            return json.loads((self.out / 'session.json').read_text(encoding='utf-8'))
        return run

    def test_attribute_only_nonpass_signals_are_never_passes(self):
        record = self.run_import("""<testsuite>
            <testcase classname="demo" name="OK" disabled="true"/>
            <testcase classname="demo" name="UNKNOWN" retry="1"/>
            <testcase classname="demo" name="FLAKY" flakyFailure="true"/>
            <testcase classname="demo" name="SKIP" executed="false"/>
        </testsuite>""")
        self.assertEqual(len(record['results']), 4)
        self.assertEqual({r['outcome'] for r in record['results']}, {'inconclusive'})

    def test_visibility_and_statuses_with_no_raw_report_copy(self):
        result = self.run_import("""
            <testsuites xmlns="urn:junit">
              <testsuite tests="999999">
                <testcase classname="demo" name="OK"><system-out>SENSITIVE</system-out></testcase>
                <testcase classname="demo" name="PROBLEM"><failure message="SENSITIVE">SENSITIVE</failure></testcase>
                <testcase classname="demo" name="UNKNOWN"><failure/></testcase>
                <testcase classname="demo" name="SKIP"><skipped/></testcase>
                <testcase classname="demo" name="DUPLICATE"><failure/></testcase>
                <testcase classname="demo" name="DUPLICATE"/>
                <testcase classname="demo" name="FLAKY"><flakyFailure/></testcase>
                <testcase classname="demo" name="ERROR"><error/></testcase>
                <testcase classname="different" name="ABSENT"/>
              </testsuite>
            </testsuites>
        """)
        rows = {row['id']: row for row in result['results']}
        self.assertEqual({k:v['outcome'] for k,v in rows.items()},
                         dict(OK='pass', PROBLEM='fail', UNKNOWN='inconclusive', SKIP='blocked',
                              DUPLICATE='inconclusive', FLAKY='inconclusive', ERROR='inconclusive'))
        self.assertEqual(rows['PROBLEM']['severity'], 'S3')
        self.assertEqual(rows['OK']['provenance'], 'reported')
        self.assertEqual(result['coverage']['not_reached'], ['ABSENT'])
        self.assertEqual(result['coverage']['blocked'], ['SKIP'])
        info = json.loads((self.out / 'junit-import.json').read_text(encoding='utf-8'))
        self.assertEqual((info['source_cases'], info['unmapped_cases']), (9, 1))
        for file in self.out.rglob('*'):
            if file.is_file():
                self.assertNotIn(b'SENSITIVE', file.read_bytes())
        audit = subprocess.run([sys.executable, str(CLI), 'audit-evidence', str(self.out / 'session.json'),
                                '--target-build', 'demo-v1', '--require-digests'], capture_output=True, text=True)
        self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)
        self.assertIn('matched | 7', audit.stdout)

    def test_unsupported_signals_cannot_be_counted_as_pass(self):
        record = self.run_import("""<testsuite>
            <testcase classname="demo" name="OK" status="failed"/>
            <testcase classname="demo" name="UNKNOWN"><arbitraryOutcome/></testcase>
            <testcase classname="demo" name="ERROR" status="passed"><error/></testcase>
            <testcase classname="demo" name="PROBLEM" failure="attribute-only"/>
            <testcase classname="demo" name="FLAKY" retries="1"/>
        </testsuite>""")
        self.assertEqual(len(record['results']), 5)
        self.assertTrue(all(row['outcome'] == 'inconclusive' for row in record['results']))

    def test_unknown_or_nested_non_suite_case_leaves_check_not_reached(self):
        record = self.run_import("""<testsuite><properties>
          <testcase classname="demo" name="OK"/>
          </properties><testcase classname="other" name="OK"/></testsuite>""")
        self.assertFalse(record['results'])
        self.assertEqual(len(record['coverage']['not_reached']), 8)

    def test_wrong_build_rejected_before_writes(self):
        result = self.run_import('<testsuite/>', build='wrong', success=False)
        self.assertIn('must match the plan', result.stderr)
        self.assertFalse(self.out.exists())

    def test_wrong_environment_rejected_before_writes(self):
        self.run_import('<testsuite/>', env='production', success=False)
        self.assertFalse(self.out.exists())

    def test_dtd_rejected(self):
        self.assertIn('DTD', self.run_import('<!DOCTYPE testsuite><testsuite/>', success=False).stderr)
        self.assertFalse(self.out.exists())

    def test_malformed_or_non_utf8_report_rejected(self):
        for source in ('<testsuite>', b'\xff\x00'):
            self.run_import(source, success=False)
        self.assertFalse(self.out.exists())

    def test_source_id_cannot_populate_two_checks(self):
        self.map_data[1]['name'] = self.map_data[0]['name']
        self.run_import('<testsuite/>', success=False)
        self.assertFalse(self.out.exists())

    def test_non_external_or_unselected_cannot_be_mapped(self):
        self.plan_data['checks'][0]['method'] = 'browser'
        self.run_import('<testsuite/>', success=False)
        self.assertFalse(self.out.exists())
        self.plan_data['checks'][0]['method'] = 'external'
        self.plan_data['checks'][0]['selected'] = False
        self.run_import('<testsuite/>', success=False)
        self.assertFalse(self.out.exists())

    def test_output_is_immutable(self):
        self.run_import('<testsuite/>')
        before = (self.out / 'session.json').read_bytes()
        self.run_import('<testsuite/>', success=False)
        self.assertEqual((self.out / 'session.json').read_bytes(), before)

    def test_shards_do_not_turn_duplicate_or_failed_retry_into_pass(self):
        shard = self.root / 'node-shard-2.xml'
        shard.write_text('<testsuite><testcase classname="demo" name="OK"/><testcase classname="demo" name="ERROR"/></testsuite>')
        record = self.run_import('<testsuite><testcase classname="demo" name="OK"><failure/></testcase></testsuite>',
                                 extra_reports=[shard])
        self.assertEqual({r['id']: r['outcome'] for r in record['results']},
                         {'OK': 'inconclusive', 'ERROR': 'pass'})
        info = json.loads((self.out / 'junit-import.json').read_text(encoding='utf-8'))
        self.assertEqual(len(info['source_digests']), 2)

    def test_import_continues_a_mixed_run_without_replaying_a_command(self):
        marker = self.root / 'run-marker'
        self.plan_data['checks'].append(
            {'id': 'COMMAND', 'title': 'CLI check', 'scope': 'cli', 'critical': True,
             'selected': True, 'method': 'command', 'cwd': str(self.root),
             'oracle': {'type': 'exit_code'}, 'argv': [sys.executable, '-c',
                 "from pathlib import Path; Path('run-marker').open('a').write('once')"]})
        self.run_import('<testsuite><testcase classname="demo" name="OK"/></testsuite>')
        base = self.root / 'base'
        ran = subprocess.run([sys.executable, str(CLI), 'run', '--plan', str(self.plan),
                              '--out', str(base), '--execute-reviewed'], capture_output=True)
        self.assertEqual(ran.returncode, 2, ran.stderr)
        original = (base / 'session.json').read_bytes()
        mixed = self.out / 'mixed.json'
        subprocess.run([sys.executable, str(CLI), 'assemble', '--plan', str(self.plan), '--base',
                        str(base / 'session.json'), '--results', str(self.out / 'observations.json'),
                        '--out', str(mixed)], check=True, capture_output=True)
        self.assertEqual((base / 'session.json').read_bytes(), original)
        self.assertEqual(marker.read_text(), 'once')
        data = json.loads(mixed.read_text(encoding='utf-8'))
        outcomes = {row['id']: row['outcome'] for row in data['results']}
        self.assertEqual((outcomes['COMMAND'], outcomes['OK'], outcomes['ABSENT']), ('pass', 'pass', 'blocked'))
        subprocess.run([sys.executable, str(CLI), 'audit-evidence', str(mixed),
                        '--target-build', 'demo-v1', '--evidence-root', str(self.root),
                        '--require-digests'], check=True, capture_output=True)

    def test_cannot_pass_same_report_path_twice(self):
        run = self.run_import('<testsuite/>', extra_reports=[self.report], success=False)
        self.assertIn('same JUnit report path', run.stderr)
        self.assertFalse(self.out.exists())

    def test_controls_no_more_than_four_mebibytes(self):
        self.run_import(b' ' * (4 * 1024 * 1024 + 1), success=False)
        self.assertFalse(self.out.exists())


if __name__ == '__main__':
    unittest.main()
