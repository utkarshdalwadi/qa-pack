import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills/qa-session-lead/scripts'))
import qa
from records import validate_record


class Portability(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_mixed_workspace(self):
        tests = ['app/test/routine_flow_test.dart', 'support/run_planner_checks.dart',
                 'lib/orders_test.go', 'api/TaxTests.cs', 'android/OrderTest.kt', 'ios/StoreTests.swift',
                 'cli/test_form.py', 'ui/cart.spec.ts', 'pay_spec.rb', 'suite.robot', 'load.jmx',
                 'src/HandlerTest.java', 'test_db.sql', 'suite.bats', 'case.feature', 'test_motor.cpp']
        for path in tests + ['app/pubspec.yaml', 'api/Tax.csproj', 'Cargo.toml', 'go.mod',
                             'project.godot', 'Package.swift', 'CMakeLists.txt', 'platformio.ini',
                             'docs/DEVICE_QA.md', 'target/test_hidden.py', '.dart_tool/sample_test.dart']:
            f = self.root / path
            f.parent.mkdir(exist_ok=True, parents=True)
            f.touch()
        data = qa.inventory(self.root)
        self.assertCountEqual(data['test_candidates'], tests)
        self.assertIn('flutter', data['tool_hints']['Dart / Flutter'])
        self.assertEqual(len(data['manifests']), 8)
        self.assertIn('docs/DEVICE_QA.md', data['specification_candidates'])

    def test_unrecognized_stack_cli(self):
        (self.root/'board.cfg').touch()
        (self.root/'motor.trace').touch()
        out = self.root/'out.json'
        subprocess.run([sys.executable, qa.__file__, 'discover', '--root', self.root,
                        '--manifest-glob', '*.cfg', '--test-glob', '*.trace', '--out', out],
                       check=True, capture_output=True)
        data = json.loads(out.read_text())
        self.assertEqual(data['test_candidates'], ['motor.trace'])
        self.assertEqual(data['manifests'], ['board.cfg'])

    def test_portable_runner_and_missing_driver(self):
        check = dict(id='probe', title='Fixture returns expected value', scope='custom:instrument',
                     method='command', critical=True, argv=[sys.executable, '-c', 'assert 2+2 == 4'],
                     oracle={'type':'exit_code'})
        profile = dict(schema_version=1, root=str(self.root), project='fixture', environment='test',
                       build='b1', checks=[check], rollback=dict(verified=False))
        record = qa.execute(qa.make_plan(profile,'release',5), self.root/'pass')
        validate_record(record)
        self.assertEqual(record['results'][0]['outcome'], 'pass')
        self.assertEqual(qa.recommendation(record,'b1')[0], 'GAP ASSESSMENT')
        check.update(scope='embedded', argv=['missing-qa-pack-instrument-driver'])
        record = qa.execute(qa.make_plan(profile,'release',5), self.root/'blocked')
        self.assertEqual(record['coverage']['blocked'], ['probe'])
        self.assertEqual(qa.recommendation(record,'b1')[0], 'HOLD')
        check.update(scope='custom: ')
        with self.assertRaises(ValueError):
            qa.make_plan(profile,'release',5)

    def test_runner_skip_and_unexpected_exit(self):
        oracle = dict(type='exit_code', blocked_codes=[77], product_fail_codes=[10])
        checks = [dict(id=str(code), title='Fixture exit status', scope='database', critical=True,
                       method='command', argv=[sys.executable, '-c', f'raise SystemExit({code})'],
                       oracle=oracle) for code in [0, 10, 77, 2]]
        profile = dict(schema_version=1, root=str(self.root), project='mixed', environment='test',
                       build='v1', checks=checks)
        record = qa.execute(qa.make_plan(profile,'release',10), self.root/'mixed')
        self.assertEqual([item['outcome'] for item in record['results']],
                         ['pass','fail','blocked','inconclusive'])
        for invalid in ([0], [10], ['77'], [True], [-1], 77):
            oracle['blocked_codes'] = invalid
            with self.assertRaises(ValueError):
                qa.validate_profile(profile)

    def test_catalog_when_node_is_available(self):
        import shutil
        if not shutil.which('node'):
            self.skipTest('Node.js unavailable')
        subprocess.run(['node', ROOT/'tests/catalog-smoke.cjs'], check=True, timeout=15)
