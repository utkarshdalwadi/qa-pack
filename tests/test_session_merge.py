import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / 'skills/qa-session-lead/scripts'))
import qa
from session_merge import merge_session


class SessionMergeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.incoming = self.root / 'browser'
        self.incoming.mkdir()
        self.output = self.root / 'combined'
        self.marker = self.root / 'executions.txt'
        self.profile = {
            'schema_version': 1, 'project': 'Mixed example', 'root': str(self.root),
            'build': 'RC1', 'environment': 'local',
            'rollback': {'verified': True, 'owner': 'tester', 'trigger': 'contract fails',
                         'mechanism': 'restore synthetic snapshot'},
            'checks': [
                {'id': 'COMMAND', 'title': 'Command contract', 'scope': 'api',
                 'critical': True, 'method': 'command', 'tags': ['release'],
                 'oracle': {'type': 'exit_code', 'pass_code': 0, 'product_fail_codes': [1]},
                 'argv': [sys.executable, '-c',
                          'from pathlib import Path; p=Path(' + repr(str(self.marker)) +
                          '); p.write_text(p.read_text()+"run\\n" if p.exists() else "run\\n")']},
                {'id': 'BROWSER', 'title': 'Rendered primary journey', 'scope': 'browser',
                 'critical': True, 'method': 'browser', 'tags': ['release'],
                 'oracle': 'Saved item remains visible after reload'}]}
        self.plan = qa.make_plan(self.profile, 'release', 10)
        self.base_root = self.root / 'commands'
        self.base = qa.execute(self.plan, self.base_root)
        self.base_before = copy.deepcopy(self.base)
        (self.incoming / 'browser.json').write_text('{"saved": true, "reloaded": true}')
        self.observations = [{'id': 'BROWSER', 'outcome': 'pass', 'provenance': 'observed',
                              'observed_at': '2026-11-06T12:00:00Z',
                              'evidence': [{'kind': 'json', 'ref': 'browser.json',
                                            'producer': 'synthetic-browser-tool', 'redacted': True}]}]

    def tearDown(self):
        self.temp.cleanup()

    def merge(self, **kwargs):
        args = dict(plan=self.plan, base=self.base, observations=self.observations,
                    base_root=self.base_root, incoming_root=self.incoming, output_root=self.output)
        args.update(kwargs)
        return merge_session(**args)

    def test_command_then_browser_finishes_without_rerunning_command(self):
        old_bytes = (self.base_root / 'session.json').read_bytes()
        record = self.merge()
        self.assertEqual('run\n', self.marker.read_text())
        self.assertEqual(['COMMAND', 'BROWSER'], record['coverage']['tested'])
        self.assertEqual([], record['coverage']['blocked'])
        self.assertEqual('GO', qa.recommendation(record, 'RC1', self.output)[0])
        self.assertEqual(self.base_before, self.base)
        self.assertEqual(old_bytes, (self.base_root / 'session.json').read_bytes())
        self.assertEqual('blocked', record['result_history'][0]['result']['outcome'])
        self.assertEqual(64, len(record['source_records'][0]['sha256']))
        for result in record['results']:
            for artifact in result['evidence']:
                self.assertFalse(Path(artifact['ref']).is_absolute())
                self.assertTrue((self.output / artifact['ref']).resolve().is_file())
        self.assertFalse(self.output.exists(), 'merge must not write files')

    def test_unattempted_inventory_remains_visible(self):
        base = copy.deepcopy(self.base)
        base['results'] = base['results'][:1]
        base['coverage'] = {'tested': ['COMMAND'], 'blocked': [], 'not_reached': ['BROWSER']}
        unchanged = self.merge(base=base, observations=[])
        self.assertEqual(['BROWSER'], unchanged['coverage']['not_reached'])
        completed = self.merge(base=base)
        self.assertEqual([], completed['coverage']['not_reached'])
        self.assertEqual([], completed['result_history'])

    def test_completed_outcomes_cannot_be_overwritten(self):
        for outcome in ('pass', 'fail', 'inconclusive'):
            with self.subTest(outcome=outcome):
                base = copy.deepcopy(self.base)
                base['results'][0]['outcome'] = outcome
                with self.assertRaisesRegex(ValueError, 'completed result cannot be replaced'):
                    self.merge(base=base, observations=[{
                        **self.observations[0], 'id': 'COMMAND'}])

    def test_identity_inventory_and_oracle_conflicts_are_rejected(self):
        for field in ('project', 'build', 'environment'):
            with self.subTest(field=field):
                base = copy.deepcopy(self.base)
                base[field] = 'another value'
                with self.assertRaisesRegex(ValueError, field):
                    self.merge(base=base)
                observations = copy.deepcopy(self.observations)
                observations[0][field] = 'another value'
                with self.assertRaisesRegex(ValueError, field):
                    self.merge(observations=observations)
        for field, value in [('oracle', 'weakened expectation'), ('critical', False),
                             ('scope', 'api'), ('title', 'another check')]:
            with self.subTest(field=field):
                observations = copy.deepcopy(self.observations)
                observations[0][field] = value
                with self.assertRaisesRegex(ValueError, field):
                    self.merge(observations=observations)
        plan = copy.deepcopy(self.plan)
        plan['checks'][1]['oracle'] = 'weakened expectation'
        with self.assertRaisesRegex(ValueError, 'oracle'):
            self.merge(plan=plan)
        plan = copy.deepcopy(self.plan)
        plan['checks'] = plan['checks'][:1]
        with self.assertRaisesRegex(ValueError, 'inventory'):
            self.merge(plan=plan)

    def test_incomplete_source_is_not_terminalized(self):
        for state in ('running', 'queued', 'cancelled'):
            with self.subTest(state=state):
                base = copy.deepcopy(self.base)
                base['execution_state'] = state
                with self.assertRaisesRegex(ValueError, 'completed'):
                    self.merge(base=base)
        base = copy.deepcopy(self.base)
        base['executions'] = [{'id': 'remote', 'status': 'running'}]
        with self.assertRaisesRegex(ValueError, 'still queued or running'):
            self.merge(base=base)

    def test_missing_evidence_and_inferred_observations_are_rejected(self):
        observations = copy.deepcopy(self.observations)
        observations[0]['evidence'][0]['ref'] = 'missing.json'
        with self.assertRaisesRegex(ValueError, 'local evidence does not exist'):
            self.merge(observations=observations)
        observations = copy.deepcopy(self.observations)
        observations[0]['provenance'] = 'inferred'
        with self.assertRaisesRegex(ValueError, 'provenance'):
            self.merge(observations=observations)

    def test_remote_evidence_is_preserved_and_history_rebases_again(self):
        observations = copy.deepcopy(self.observations)
        observations[0]['evidence'][0]['ref'] = 'tool:browser/session-218'
        record = self.merge(observations=observations)
        self.assertEqual('tool:browser/session-218', record['results'][1]['evidence'][0]['ref'])
        later_root = self.root / 'later'
        again = self.merge(base=record, observations=[], base_root=self.output,
                           output_root=later_root)
        artifact = again['results'][0]['evidence'][0]
        self.assertTrue((later_root / artifact['ref']).resolve().is_file())
        self.assertEqual(2, len(again['source_records']))
        self.assertEqual(record['result_history'], again['result_history'])


if __name__ == '__main__':
    unittest.main()
