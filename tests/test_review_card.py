"""Exercise the compact review entry point through the shipped CLI."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / 'skills/qa-session-lead/scripts/qa.py'


class ReviewCardTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.run_dir = self.root / 'run'
        self.run_dir.mkdir()
        self.metadata = self.artifact('meta.json', producer='qa-pack-command')
        self.detail = self.artifact('detail (#1).json')
        self.control = self.artifact('control.log')
        self.results = [
            {'id': 'LESSER', 'outcome': 'fail', 'severity': 'S3', 'evidence': [self.metadata]},
            {'id': 'FOCUS', 'outcome': 'fail', 'severity': 'S1', 'evidence': [self.metadata, self.detail],
             'reason': '[click](https://example.invalid)\n<script>bad</script>\x1b[31m'},
            {'id': 'CONTROL', 'outcome': 'pass', 'evidence': [self.control]},
        ]
        for result in self.results:
            result.update(scope='api', critical=True, oracle='Spec contract', provenance='observed')
        self.session = {
            'schema_version': 2, 'build': 'candidate', 'environment': 'local',
            'results': self.results,
            'inventory': [{k: r[k] for k in ('id', 'scope', 'critical')} for r in self.results]
                         + [{'id': 'UNTESTED', 'scope': 'browser', 'critical': False}],
            'coverage': {'tested': [r['id'] for r in self.results], 'not_reached': ['UNTESTED']},
        }

    def artifact(self, name, producer='fixture'):
        data = ('contents of ' + name).encode()
        (self.run_dir / name).write_bytes(data)
        return {'kind': 'log', 'ref': name, 'redacted': True,
                'sha256': hashlib.sha256(data).hexdigest(), 'producer': producer}

    def report(self, *args, target='candidate', code=0, review=True):
        record = self.run_dir / 'session.json'
        record.write_text(json.dumps(self.session), encoding='utf-8')
        out = self.root / 'review' / 'output.md'
        out.unlink(missing_ok=True)
        command = [sys.executable, str(CLI), 'report', str(record),
                   '--target-build', target, '--out', str(out)]
        if review:
            command.append('--review-card')
        run = subprocess.run([*command, *args], capture_output=True, text=True)
        self.assertEqual(code, run.returncode, run.stdout + run.stderr)
        return out.read_text(encoding='utf-8') if code == 0 else run.stderr

    def test_prioritizes_failure_and_links_diagnostic_then_explicit_control(self):
        text = self.report('--control', 'CONTROL')
        self.assertIn('**HOLD** (declared checks only)', text)
        self.assertIn('First to review: FOCUS (fail)', text)
        self.assertIn('2 fail, 0 blocked, 0 inconclusive, 1 not reached', text)
        self.assertIn('Criterion: Spec contract', text)
        self.assertNotIn('First to review: LESSER', text)
        self.assertIn('[Open matched attachment 2](../run/detail%20%28%231%29.json)', text)
        self.assertIn('[Open matched attachment 1](../run/control.log)', text)
        self.assertNotIn('](' + 'https://', text)
        self.assertNotIn('<script>', text)
        self.assertNotIn(chr(27), text)

    def test_wrong_build_and_running_withhold_links(self):
        self.assertNotIn('](../run/', self.report('--control', 'CONTROL', target='other'))
        self.session['execution_state'] = 'running'
        self.assertNotIn('](../run/', self.report('--control', 'CONTROL'))

    def test_changed_missing_legacy_and_not_cleared_files_are_not_linked(self):
        (self.run_dir / self.detail['ref']).write_bytes(b'changed')
        (self.run_dir / self.metadata['ref']).unlink()
        text = self.report()
        self.assertIn('**NEEDS REVIEW**', text)
        self.assertIn('No matching local attachment', text)
        self.assertNotIn('](../run/', text)
        self.detail.pop('sha256')
        self.metadata['redacted'] = False
        self.assertNotIn('](../run/', self.report())

    def test_changed_diagnostic_does_not_fall_back_to_matching_exit_metadata(self):
        (self.run_dir / self.detail['ref']).write_bytes(b'changed')
        text = self.report('--control', 'CONTROL')
        self.assertIn('Evidence link withheld: check-specific evidence needs review.', text)
        self.assertNotIn('meta.json', text)
        self.assertIn('](../run/control.log)', text)

    def test_matching_active_files_are_not_linked(self):
        self.results[1]['evidence'] = [self.artifact('active.html')]
        self.assertIn('Matching attachments are not linked', self.report())

    def test_control_must_be_explicit_and_passing(self):
        self.assertNotIn('Passing comparison', self.report())
        self.assertIn('recorded passing check', self.report('--control', 'FOCUS', code=2))
        self.assertIn('requires --review-card', self.report('--control', 'CONTROL', code=2, review=False))

    def test_empty_record_names_unreached_and_does_not_imply_pass(self):
        self.session['results'] = []
        self.session['coverage'] = {'tested': [], 'not_reached': [item['id'] for item in self.session['inventory']]}
        text = self.report()
        self.assertIn('No recorded failure to replay', text)
        self.assertNotIn('**GO**', text)


if __name__ == '__main__':
    unittest.main()
