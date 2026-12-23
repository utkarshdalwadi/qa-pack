"""Evidence audits exercise the installed CLI and immutable local artifacts."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / 'skills/qa-session-lead/scripts/qa.py'


class EvidenceAuditTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name)
        self.run_dir = self.root / 'run'
        self.run_dir.mkdir()
        self.record = self.run_dir / 'session.json'
        self.file = self.run_dir / 'private.log'
        self.file.write_bytes(b'original evidence')
        self.artifact = {'kind': 'log', 'ref': self.file.name, 'redacted': True,
                         'sha256': hashlib.sha256(self.file.read_bytes()).hexdigest()}
        self.result = {'id': 'PRIVATE-CHECK', 'outcome': 'pass', 'provenance': 'observed',
                       'oracle': 'shows receipt', 'evidence': [self.artifact]}
        self.session = {'schema_version': 2, 'build': 'private-build', 'environment': 'local',
                        'coverage': {'tested': ['PRIVATE-CHECK'], 'not_reached': []},
                        'results': [self.result]}

    def check_audit(self, *args, code=0, target='private-build', env=None):
        self.record.write_text(json.dumps(self.session), encoding='utf-8')
        j = len(list(self.root.glob('detail-*.json')))
        out = self.root / f'detail-{j}.json'
        cmd = [sys.executable, str(CLI), 'audit-evidence', str(self.record), '--target-build',
               target, '--out', str(out), *args]
        run = subprocess.run(cmd, capture_output=True, text=True, env=env)
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        self.assertNotIn('PRIVATE-CHECK', run.stdout)
        self.assertNotIn('private.log', run.stdout)
        return json.loads(out.read_text(encoding='utf-8')) if out.exists() else None

    def test_blank_criterion_cannot_substantiate_a_pass(self):
        self.result['oracle'] = '  \t '
        data = self.check_audit('--require-digests', code=1)
        self.assertEqual(data['counts'], {'matched': 1, 'unsubstantiated_result': 1})

    def test_windows_reference_matches_audited_file_in_both_reports(self):
        (self.run_dir / 'logs').mkdir()
        self.file.rename(self.run_dir / 'logs' / self.file.name)
        self.artifact['ref'] = r'logs\private.log'
        self.session['inventory'] = [{'id': self.result['id'], 'scope': 'api', 'critical': True}]
        self.session['rollback'] = dict(verified=True, owner='team', trigger='failure', mechanism='revert')
        self.check_audit('--require-digests')
        for name, flags in [('full', []), ('card', ['--review-card', '--control', self.result['id']])]:
            out = self.root / (name + '.md')
            subprocess.run([sys.executable, str(CLI), 'report', str(self.record),
                            '--target-build', 'private-build', '--out', str(out), *flags],
                           check=True, capture_output=True)
            report = out.read_text(encoding='utf-8')
            self.assertIn('**GO**', report)
            self.assertIn('run/logs/private.log', report.replace(chr(92), '/'))

    def test_digest_match_requires_no_changes(self):
        before = self.file.read_bytes()
        data = self.check_audit('--require-digests')
        self.assertEqual(data['counts'], {'matched': 1})
        self.assertEqual(before, self.file.read_bytes())

    def test_modified_and_missing_are_distinct(self):
        self.file.write_bytes(b'changed')
        self.assertEqual(self.check_audit(code=1)['counts'], {'digest_mismatch': 1})
        self.file.unlink()
        self.assertEqual(self.check_audit(code=1)['counts'], {'missing': 1})

    def test_presence_only_is_never_reported_as_digest_match(self):
        del self.artifact['sha256']
        self.assertEqual(self.check_audit()['counts'], {'present_without_digest': 1})
        self.assertEqual(self.check_audit('--require-digests', code=1)['blocking_findings'], 1)

    def test_empty_and_oversized_evidence_are_not_valid(self):
        self.file.write_bytes(b'')
        self.assertEqual(self.check_audit(code=1)['counts'], {'empty_file': 1})
        with self.file.open('wb') as stream:
            stream.truncate(64 * 1024 * 1024 + 1)
        self.assertEqual(self.check_audit(code=1)['counts'], {'size_limit': 1})

    def test_external_is_not_fetched(self):
        self.artifact['ref'] = 'https://example.invalid/private'
        self.assertEqual(self.check_audit(code=1)['counts'], {'external_reference': 1})

    def test_outside_default_root_requires_explicit_common_parent(self):
        path = self.root / 'sibling.log'
        self.file.replace(path)
        self.artifact['ref'] = '../sibling.log'
        self.assertEqual(self.check_audit(code=1)['counts'], {'unsafe_path': 1})
        self.assertEqual(self.check_audit('--evidence-root', str(self.root))['counts'], {'matched': 1})

    def test_normalized_absolute_and_linked_refs_are_rejected(self):
        self.artifact['ref'] = str(self.file)
        self.assertEqual(self.check_audit(code=1)['counts'], {'unsafe_path': 1})
        link = self.run_dir / 'link.log'
        try:
            link.symlink_to(self.file)
        except (NotImplementedError, OSError):
            self.skipTest('symlinks unavailable')
        self.artifact['ref'] = link.name
        self.assertEqual(self.check_audit(code=1)['counts'], {'unsafe_path': 1})

    def test_wrong_build_and_not_cleared(self):
        self.artifact['redacted'] = False
        data = self.check_audit(code=1, target='other-build')
        self.assertEqual(data['counts'], {'not_cleared_for_sharing': 1, 'wrong_build': 1})

    def test_report_provenance_and_oracle(self):
        del self.result['provenance']
        self.result['oracle'] = None
        self.result['evidence'] = []
        self.assertEqual(self.check_audit(code=1)['counts'], {'no_evidence': 1, 'unsubstantiated_result': 1})

    def test_empty_and_running_never_pass(self):
        self.session['results'] = []
        self.session['coverage']['tested'] = []
        self.session['execution_state'] = 'running'
        self.assertEqual(self.check_audit(code=1)['counts'], {'no_pass_or_fail_results': 1, 'nonterminal_record': 1})

    def test_github_summary_redacts_paths_and_identifiers_demonstrably(self):
        summary = self.root / 'summary.md'
        result = self.check_audit('--github-summary', env={**os.environ, 'GITHUB_STEP_SUMMARY': str(summary)})
        self.assertEqual(result['status'], 'PASSED')
        rendered = summary.read_text(encoding='utf-8')
        self.assertIn('matched | 1', rendered)
        for secret in ('PRIVATE-CHECK', 'private-build', 'private.log', 'original evidence'):
            self.assertNotIn(secret, rendered)

    def test_report_holds_on_digest_mismatch_even_when_checks_pass(self):
        self.result.update(scope='api', critical=True)
        self.session['inventory'] = [{'id': self.result['id'], 'scope': 'api', 'critical': True}]
        self.session['rollback'] = {'verified': True, 'owner': 'team', 'trigger': 'bad results', 'mechanism': 'revert'}
        self.record.write_text(json.dumps(self.session), encoding='utf-8')
        for name, expected in [('before', 'GO'), ('after', 'HOLD')]:
            if name == 'after':
                self.file.write_bytes(b'changed')
            out = self.root / f'{name}.md'
            subprocess.run([sys.executable, str(CLI), 'report', str(self.record),
                            '--target-build', 'private-build', '--out', str(out)], check=True, capture_output=True)
            self.assertIn(f'**{expected}**', out.read_text(encoding='utf-8'))

    def test_invalid_digest_is_not_presence_only(self):
        self.artifact['sha256'] = 42
        self.assertEqual(self.check_audit(code=1)['counts'], {'invalid_digest': 1})


if __name__ == '__main__':
    unittest.main()
