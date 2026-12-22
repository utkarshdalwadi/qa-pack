import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'skills/qa-session-lead/scripts/qa.py'

TRX = """<?xml version="1.0" encoding="UTF-8"?>
<TestRun id="run" xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010">
  <Results>
    <UnitTestResult testId="t1" testName="Discount_IsApplied" outcome="Passed" />
    <UnitTestResult testId="t2" testName="Total_IsRounded" outcome="Failed"><Output><ErrorInfo><Message>secret</Message></ErrorInfo></Output></UnitTestResult>
    <UnitTestResult testId="t3" testName="Refund_IsQueued" outcome="NotExecuted" />
    <UnitTestResult testId="t4" testName="Courier_IsAssigned" outcome="Inconclusive" />
    <UnitTestResult testId="t5" testName="Slot_IsHeld" outcome="Passed" />
    <UnitTestResult testId="t5" testName="Slot_IsHeld" outcome="Failed" />
    <UnitTestResult testId="t6" testName="Webhook_Times" outcome="Timeout" />
    <UnitTestResult testId="t7" testName="Unmapped_Test" outcome="Passed" />
  </Results>
  <TestDefinitions>
    <UnitTest id="t1" name="Discount_IsApplied"><TestMethod className="Shop.Tests.CheckoutTests, Shop.Tests, Version=1.0.0.0" name="Discount_IsApplied" /></UnitTest>
    <UnitTest id="t2" name="Total_IsRounded"><TestMethod className="Shop.Tests.CheckoutTests" name="Total_IsRounded" /></UnitTest>
    <UnitTest id="t3" name="Refund_IsQueued"><TestMethod className="Shop.Tests.CheckoutTests" name="Refund_IsQueued" /></UnitTest>
    <UnitTest id="t4" name="Courier_IsAssigned"><TestMethod className="Shop.Tests.CheckoutTests" name="Courier_IsAssigned" /></UnitTest>
    <UnitTest id="t5" name="Slot_IsHeld"><TestMethod className="Shop.Tests.CheckoutTests" name="Slot_IsHeld" /></UnitTest>
    <UnitTest id="t6" name="Webhook_Times"><TestMethod className="Shop.Tests.CheckoutTests" name="Webhook_Times" /></UnitTest>
  </TestDefinitions>
</TestRun>
"""

FLUTTER_EVENTS = [
    {'type': 'start', 'protocolVersion': '0.1.1'},
    {'type': 'suite', 'suite': {'id': 0, 'platform': 'vm', 'path': '/home/dev/app/test/cart_test.dart'}},
    {'type': 'testStart', 'test': {'id': 1, 'name': 'loading /home/dev/app/test/cart_test.dart', 'suiteID': 0}},
    {'type': 'testDone', 'testID': 1, 'result': 'success', 'skipped': False, 'hidden': True},
    {'type': 'testStart', 'test': {'id': 2, 'name': 'cart adds an item', 'suiteID': 0}},
    {'type': 'testDone', 'testID': 2, 'result': 'success', 'skipped': False, 'hidden': False},
    {'type': 'testStart', 'test': {'id': 3, 'name': 'cart totals', 'suiteID': 0}},
    {'type': 'error', 'testID': 3, 'error': 'secret', 'stackTrace': 'secret', 'isFailure': True},
    {'type': 'testDone', 'testID': 3, 'result': 'failure', 'skipped': False, 'hidden': False},
    {'type': 'testStart', 'test': {'id': 4, 'name': 'cart sync', 'suiteID': 0}},
    {'type': 'testDone', 'testID': 4, 'result': 'success', 'skipped': True, 'hidden': False},
    {'type': 'testStart', 'test': {'id': 5, 'name': 'cart crash', 'suiteID': 0}},
    {'type': 'testDone', 'testID': 5, 'result': 'error', 'skipped': False, 'hidden': False},
    {'type': 'testStart', 'test': {'id': 6, 'name': 'cart retries', 'suiteID': 0}},
    {'type': 'testDone', 'testID': 6, 'result': 'failure', 'skipped': False, 'hidden': False},
    {'type': 'testStart', 'test': {'id': 7, 'name': 'cart retries', 'suiteID': 0}},
    {'type': 'testDone', 'testID': 7, 'result': 'success', 'skipped': False, 'hidden': False},
    {'type': 'testStart', 'test': {'id': 8, 'name': 'cart never finished', 'suiteID': 0}},
    {'type': 'done', 'success': False},
]


class ResultFormatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def plan(self, ids):
        checks = [{'id': key, 'title': key, 'scope': 'api', 'critical': True, 'selected': True,
                   'method': 'external', 'oracle': 'expected', 'cwd': str(self.root), 'severity_on_fail': 'S2'}
                  for key in ids]
        return {'schema_version': 1, 'project': 'sample', 'build': 'b1', 'environment': 'local',
                'rollback': {'verified': False}, 'root': str(self.root), 'checks': checks,
                'preset': 'release', 'budget_seconds': 10}

    def run_import(self, fmt, report, mapping, ids, success=True):
        (self.root / 'report').write_text(report, encoding='utf-8')
        (self.root / 'map.json').write_text(json.dumps(mapping), encoding='utf-8')
        (self.root / 'plan.json').write_text(json.dumps(self.plan(ids)), encoding='utf-8')
        out = self.root / 'out'
        result = subprocess.run(
            [sys.executable, str(CLI), 'import-results', '--format', fmt, '--report', str(self.root / 'report'),
             '--mapping', str(self.root / 'map.json'), '--plan', str(self.root / 'plan.json'),
             '--source-build', 'b1', '--source-environment', 'local', '--out', str(out)],
            capture_output=True, text=True, timeout=30)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            observations = json.loads((out / 'observations.json').read_text(encoding='utf-8'))
            return {o['id']: o for o in observations}, out
        self.assertNotEqual(result.returncode, 0)
        return result, out

    def test_trx_outcomes(self):
        cls = 'Shop.Tests.CheckoutTests'
        mapping = [
            {'id': 'PASS', 'classname': cls, 'name': 'Discount_IsApplied'},
            {'id': 'FAIL', 'classname': cls, 'name': 'Total_IsRounded', 'failure_is_product_assertion': True},
            {'id': 'SKIP', 'classname': cls, 'name': 'Refund_IsQueued'},
            {'id': 'ODD', 'classname': cls, 'name': 'Courier_IsAssigned'},
            {'id': 'DUP', 'classname': cls, 'name': 'Slot_IsHeld'},
            {'id': 'TIMEOUT', 'classname': cls, 'name': 'Webhook_Times'},
            {'id': 'ABSENT', 'classname': cls, 'name': 'Not_In_Report'},
        ]
        ids = [m['id'] for m in mapping]
        got, out = self.run_import('trx', TRX, mapping, ids)
        self.assertEqual(got['PASS']['outcome'], 'pass')
        self.assertEqual(got['FAIL']['outcome'], 'fail')
        self.assertEqual(got['SKIP']['outcome'], 'blocked')
        self.assertEqual(got['ODD']['outcome'], 'inconclusive')
        self.assertEqual(got['DUP']['outcome'], 'inconclusive')
        self.assertEqual(got['TIMEOUT']['outcome'], 'inconclusive')
        self.assertNotIn('ABSENT', got)
        self.assertEqual(got['PASS']['evidence'][0]['producer'], 'qa-pack-trx')
        stats = json.loads((out / 'trx-import.json').read_text(encoding='utf-8'))
        self.assertEqual(stats['format'], 'trx')
        self.assertEqual(stats['source_cases'], 8)
        self.assertNotIn('secret', ''.join(p.read_text(encoding='utf-8') for p in out.rglob('*.json')))

    def test_trx_rejects_doctype(self):
        bad = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><TestRun/>'
        result, _ = self.run_import('trx', bad, [{'id': 'A', 'classname': '', 'name': 'a'}], ['A'], success=False)
        self.assertIn('not supported', result.stderr)

    def test_trx_rejects_wrong_root(self):
        result, _ = self.run_import('trx', '<testsuite/>', [{'id': 'A', 'classname': '', 'name': 'a'}], ['A'], success=False)
        self.assertIn('TestRun', result.stderr)

    def test_flutter_outcomes(self):
        lines = ['Running "flutter pub get" in app...'] + [json.dumps(e) for e in FLUTTER_EVENTS]
        suite = 'test/cart_test.dart'
        mapping = [
            {'id': 'PASS', 'classname': suite, 'name': 'cart adds an item'},
            {'id': 'FAIL', 'classname': suite, 'name': 'cart totals', 'failure_is_product_assertion': True},
            {'id': 'SKIP', 'classname': suite, 'name': 'cart sync'},
            {'id': 'ERROR', 'classname': suite, 'name': 'cart crash'},
            {'id': 'RETRY', 'classname': suite, 'name': 'cart retries'},
            {'id': 'OPEN', 'classname': suite, 'name': 'cart never finished'},
            {'id': 'LOADING', 'classname': suite, 'name': 'loading /home/dev/app/test/cart_test.dart'},
        ]
        ids = [m['id'] for m in mapping]
        got, out = self.run_import('flutter', '\n'.join(lines) + '\n', mapping, ids)
        self.assertEqual(got['PASS']['outcome'], 'pass')
        self.assertEqual(got['FAIL']['outcome'], 'fail')
        self.assertEqual(got['SKIP']['outcome'], 'blocked')
        self.assertEqual(got['ERROR']['outcome'], 'inconclusive')
        self.assertEqual(got['RETRY']['outcome'], 'inconclusive')
        self.assertEqual(got['OPEN']['outcome'], 'inconclusive')
        self.assertNotIn('LOADING', got)
        stats = json.loads((out / 'flutter-import.json').read_text(encoding='utf-8'))
        self.assertEqual(stats['source_cases'], 7)
        self.assertNotIn('secret', ''.join(p.read_text(encoding='utf-8') for p in out.rglob('*.json')))

    def test_flutter_rejects_broken_json_line(self):
        result, _ = self.run_import('flutter', '{"type": "testStart"\n', [{'id': 'A', 'classname': '', 'name': 'a'}], ['A'], success=False)
        self.assertIn('could not be parsed', result.stderr)

    def test_import_junit_still_works_through_import_results(self):
        xml = '<testsuite><testcase classname="c" name="a"/></testsuite>'
        got, out = self.run_import('junit', xml, [{'id': 'A', 'classname': 'c', 'name': 'a'}], ['A'])
        self.assertEqual(got['A']['outcome'], 'pass')
        self.assertTrue((out / 'junit-import.json').exists())


if __name__ == '__main__':
    unittest.main()
