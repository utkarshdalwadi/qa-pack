import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/qa-session-lead/scripts'
GATE = SCRIPTS / 'done_gate.py'
QA = SCRIPTS / 'qa.py'


def entry(kind, text, when):
    stamp = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(when)) + 'Z'
    return {'type': kind, 'timestamp': stamp, 'message': {'role': kind, 'content': [{'type': 'text', 'text': text}]}}


class DoneGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.transcript = self.project / 'transcript.jsonl'

    def write_transcript(self, final_text, prompt_at=None):
        prompt_at = time.time() - 30 if prompt_at is None else prompt_at
        lines = [entry('user', 'Fix the login bug', prompt_at),
                 {'type': 'user', 'timestamp': None, 'message': {'role': 'user', 'content': [{'type': 'tool_result', 'content': 'ok'}]}},
                 entry('assistant', final_text, prompt_at + 5)]
        self.transcript.write_text('\n'.join(json.dumps(line) for line in lines) + '\n', encoding='utf-8')

    def gate(self, **extra):
        payload = {'transcript_path': str(self.transcript), 'stop_hook_active': False, **extra}
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.project))
        return subprocess.run([sys.executable, str(GATE)], input=json.dumps(payload), capture_output=True, text=True, env=env, timeout=60)

    def make_session(self, fail=False):
        checks = [{'id': 'LOGIN', 'title': 'Login succeeds', 'scope': 'cli', 'critical': True, 'tags': ['smoke'],
                   'method': 'command', 'argv': [sys.executable, '-c', 'import sys; sys.exit(10)' if fail else 'pass'],
                   'oracle': {'type': 'exit_code', 'product_fail_codes': [10]}}]
        profile = {'schema_version': 1, 'project': 'gate', 'root': str(self.project), 'build': 'rc1', 'environment': 'local',
                   'rollback': {'verified': False}, 'checks': checks}
        qa_dir = self.project / '.qa'
        qa_dir.mkdir(exist_ok=True)
        (qa_dir / 'profile.json').write_text(json.dumps(profile))
        run = lambda *a: subprocess.run([sys.executable, str(QA), *a], cwd=self.project, capture_output=True, text=True, timeout=60)
        self.assertEqual(0, run('plan', '--profile', '.qa/profile.json', '--out', '.qa/plan.json').returncode)
        run('run', '--plan', '.qa/plan.json', '--execute-reviewed', '--out', '.qa/run')
        self.assertTrue((qa_dir / 'run/session.json').is_file())

    def test_message_without_a_claim_passes(self):
        self.write_transcript('I looked at the login code. Should I change the token check?')
        self.assertEqual(0, self.gate().returncode)

    def test_claim_without_a_record_is_held_back(self):
        self.write_transcript('Fixed the bug. All tests pass now.')
        result = self.gate()
        self.assertEqual(2, result.returncode)
        self.assertIn('no QA session record', result.stderr)
        self.assertIn('all tests pass', result.stderr)

    def test_hedged_claim_passes(self):
        self.write_transcript('The fix is in, but it is unverified: I could not run the tests here.')
        self.assertEqual(0, self.gate().returncode)

    def test_second_stop_in_the_same_turn_is_not_blocked_again(self):
        self.write_transcript('Everything works now.')
        self.assertEqual(0, self.gate(stop_hook_active=True).returncode)

    def test_claim_with_fresh_passing_record_passes(self):
        self.write_transcript('Ran the smoke check: it works now.', prompt_at=time.time() - 60)
        self.make_session()
        result = self.gate()
        self.assertEqual(0, result.returncode, result.stderr)

    def test_record_from_before_the_prompt_does_not_count(self):
        self.make_session()
        old = time.time() - 3600
        for path in (self.project / '.qa').rglob('*'):
            os.utime(path, (old, old))
        self.write_transcript('It works now.', prompt_at=time.time() - 60)
        result = self.gate()
        self.assertEqual(2, result.returncode)
        self.assertIn('no QA session record', result.stderr)

    def test_record_with_a_failed_check_is_held_back(self):
        self.write_transcript('All tests pass, ready to merge.', prompt_at=time.time() - 60)
        self.make_session(fail=True)
        result = self.gate()
        self.assertEqual(2, result.returncode)
        self.assertIn('failed check', result.stderr)
        self.assertIn('LOGIN', result.stderr)

    def test_edited_evidence_is_held_back(self):
        self.write_transcript('Verified that it works.', prompt_at=time.time() - 60)
        self.make_session()
        session = json.loads((self.project / '.qa/run/session.json').read_text())
        ref = next(e['ref'] for r in session['results'] for e in r.get('evidence', []))
        target = self.project / '.qa/run' / ref
        target.write_text(target.read_text() + '\n')
        result = self.gate()
        self.assertEqual(2, result.returncode)
        self.assertIn('evidence audit', result.stderr)

    def test_bad_input_never_blocks(self):
        result = subprocess.run([sys.executable, str(GATE)], input='not json', capture_output=True, text=True, timeout=30)
        self.assertEqual(0, result.returncode)


if __name__ == '__main__':
    unittest.main()
