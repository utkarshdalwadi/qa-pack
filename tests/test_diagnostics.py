import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / 'skills/qa-session-lead/scripts'))
from diagnostics import MAX_TOTAL_BYTES, collect_diagnostics, validate_diagnostic_specs


def report(path, kind='json'):
    return {'path': path, 'kind': kind, 'sanitized': True}


class DiagnosticsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'project'
        self.root.mkdir()
        self.out = Path(self.tmp.name) / 'run'
        self.started = time.time() - 1

    def tearDown(self):
        self.tmp.cleanup()

    def collect(self, specs, **kwargs):
        return collect_diagnostics(specs, project_root=self.root,
                                   output_dir=self.out / 'evidence/diagnostics',
                                   evidence_root=self.out,
                                   started_at=self.started, **kwargs)

    def test_specs_require_explicit_sanitized_local_text_reports(self):
        self.assertEqual([], validate_diagnostic_specs(None))
        original = report('reports/./assertions.json')
        self.assertEqual('reports/assertions.json', validate_diagnostic_specs([original])[0]['path'])
        self.assertEqual('reports/./assertions.json', original['path'])
        cases = [report('../outside.json'), report('/tmp/outside.json'), report('a/../../x'),
                 report('C:/outside.json'), report('a\\b.json'), report('.'),
                 report('response.har', 'har'), {**report('a'), 'sanitized': False},
                 {'path': 'a', 'kind': 'json'}, {**report('a'), 'unknown': 'ignored?'}]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                validate_diagnostic_specs([case])
        with self.assertRaises(ValueError):
            validate_diagnostic_specs([report('a'), report('./a')])
        with self.assertRaises(ValueError):
            validate_diagnostic_specs([report(str(i)) for i in range(17)])

    def test_failing_assertion_command_retains_actionable_json_without_reinterpretation(self):
        program = "import json; from pathlib import Path; Path('assertions.json').write_text(json.dumps({'assertion':'one order after retry','expected':1,'actual':2})); raise SystemExit(1)"
        started = time.time()
        command = subprocess.run([sys.executable, '-c', program], cwd=self.root,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.started = started
        result = self.collect([report('assertions.json')])
        self.assertEqual(1, command.returncode)
        self.assertEqual('collected', result['diagnostics'][0]['status'])
        evidence = result['evidence'][0]
        self.assertEqual('json', evidence['kind'])
        self.assertTrue(evidence['redacted'])
        self.assertEqual('caller_attested', evidence['sanitization'])
        self.assertEqual({'assertion': 'one order after retry', 'expected': 1, 'actual': 2},
                         json.loads((self.out / evidence['ref']).read_text()))
        self.assertNotIn('outcome', result)
        self.assertNotIn('scope', result)
        self.assertIn('does not redact or verify safety', result['diagnostics'][0]['reason'])

    def test_only_explicit_utf8_text_is_copied_immutably(self):
        (self.root / 'approved.log').write_text('Expected 1; observed 2. café\n', encoding='utf-8')
        (self.root / 'private.log').write_text('never collect this unrelated file')
        result = self.collect([report('approved.log', 'log')])
        saved = self.out / result['evidence'][0]['ref']
        self.assertEqual((self.root / 'approved.log').read_bytes(), saved.read_bytes())
        self.assertEqual(len(saved.read_bytes()), result['total_bytes'])
        second = self.collect([report('approved.log', 'log')])
        self.assertEqual('unavailable', second['diagnostics'][0]['status'])
        self.assertEqual([], second['evidence'])
        self.assertEqual(1, len(list(self.out.rglob('*.log'))))

    def test_missing_stale_and_invalid_reports_are_visible_without_evidence(self):
        (self.root / 'old.json').write_text('{}')
        os.utime(self.root / 'old.json', (self.started - 20, self.started - 20))
        (self.root / 'bad.json').write_text('{broken')
        (self.root / 'binary.log').write_bytes(b'\xff\xfe')
        (self.root / 'nonstandard.json').write_text('{"number": NaN}')
        result = self.collect([report('missing.json'), report('old.json'), report('bad.json'),
                               report('binary.log', 'log'), report('nonstandard.json')])
        self.assertEqual(['missing', 'stale', 'invalid', 'invalid', 'invalid'],
                         [entry['status'] for entry in result['diagnostics']])
        self.assertEqual([], result['evidence'])
        self.assertFalse(self.out.exists())

    def test_total_cap_rejects_whole_reports_instead_of_truncating(self):
        (self.root / 'first.log').write_bytes(b'a' * 10)
        (self.root / 'second.log').write_bytes(b'b' * 11)
        result = self.collect([report('first.log', 'log'), report('second.log', 'log')],
                              max_total_bytes=20)
        self.assertEqual(['collected', 'oversize'], [x['status'] for x in result['diagnostics']])
        self.assertEqual(10, result['total_bytes'])
        self.assertEqual(1, len(result['evidence']))
        with self.assertRaises(ValueError):
            self.collect([], max_total_bytes=MAX_TOTAL_BYTES + 1)

    @unittest.skipUnless(hasattr(os, 'symlink'), 'symlinks unavailable')
    def test_file_and_directory_symlinks_cannot_escape_or_alias_sources(self):
        outside = Path(self.tmp.name) / 'outside'
        outside.mkdir()
        (outside / 'report.json').write_text('{"private":true}')
        (self.root / 'local.json').write_text('{}')
        (self.root / 'file.json').symlink_to(outside / 'report.json')
        (self.root / 'directory').symlink_to(outside, target_is_directory=True)
        (self.root / 'alias.json').symlink_to(self.root / 'local.json')
        result = self.collect([report('file.json'), report('directory/report.json'), report('alias.json')])
        self.assertEqual(['rejected'] * 3, [x['status'] for x in result['diagnostics']])
        self.assertEqual([], result['evidence'])
        self.assertFalse(self.out.exists())

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'FIFOs unavailable')
    def test_nonregular_source_is_rejected_without_waiting_for_a_writer(self):
        os.mkfifo(self.root / 'pipe.log')
        result = self.collect([report('pipe.log', 'log')])
        self.assertEqual('rejected', result['diagnostics'][0]['status'])

    def test_timestamp_and_output_configuration_are_checked(self):
        with self.assertRaises(ValueError):
            collect_diagnostics([], project_root=self.root, output_dir=self.out,
                                started_at='2026-11-06T12:00:00')
        with self.assertRaises(ValueError):
            collect_diagnostics([], project_root=self.root, output_dir=self.out,
                                evidence_root=self.root, started_at=self.started)
        result = collect_diagnostics([], project_root=self.root, output_dir=self.out,
                                     started_at='2026-11-06T12:00:00Z')
        self.assertEqual([], result['evidence'])


if __name__ == '__main__':
    unittest.main()
