import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).parents[1] / 'skills/qa-session-lead/scripts'
sys.path.insert(0, str(SCRIPTS))
import records


class RecordsTest(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'record.md'; p.write_text(text)
            return records.load_record(p)

    def test_actual_template_round_trip_preserves_provenance(self):
        text = (SCRIPTS.parent / 'references/session-record.md').read_text()
        raw = re.search(r'```markdown\n---\n(.*?)\n---', text, re.S).group(1)
        record = self.read('---\n' + raw + '\n---\n# Session\n')
        self.assertEqual(2, record['schema_version'])
        self.assertEqual('remote-218', record['results'][0]['execution_id'])
        self.assertEqual('20260730T094500Z', record['source_runs'][0]['run_id'])

    def test_legacy_v1_and_json_files_remain_readable(self):
        data = {'schema_version': 1, 'coverage': {}, 'results': []}
        self.assertEqual(data, self.read(json.dumps(data)))
        self.assertEqual(data, self.read('---\n' + json.dumps(data) + '\n---\n'))

    def test_delimiter_in_json_string_is_not_boundary(self):
        data = {'schema_version': 1, 'build': 'build---rc1', 'results': []}
        self.assertEqual(data, self.read('---\n' + json.dumps(data) + '\n---\n'))

    def test_duplicate_result_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate id'):
            records.validate_record({'schema_version': 1, 'results': [{'id':'AUTH','outcome':'fail'},{'id':'AUTH','outcome':'pass'}]})

    def test_invalid_inputs_fail_with_actionable_errors(self):
        cases = [[], {'schema_version': True}, {'schema_version': 3}, {'schema_version':1,'results':{}},
                 {'schema_version':1,'results':[{'id':'A','outcome':'skipped'}]},
                 {'schema_version':1,'coverage':{'tested':['a'],'not_reached':['a']}},
                 {'schema_version':1,'results':[{'id':'A','outcome':'blocked'}]},
                 {'schema_version':1,'results':[{'id':'A','outcome':'pass','provenance':'inferred'}]},
                 {'schema_version':1,'results':[{'id':'A','outcome':'pass','evidence':[{'kind':'log','ref':'a','redacted':'true'}]}]}]
        for data in cases:
            with self.subTest(data=data), self.assertRaises(ValueError):
                records.validate_record(data)

    def test_missing_boundary_and_invalid_json_are_rejected(self):
        for text in ['---\n{}', '---\nnope\n---', 'xxx\n---\n{}\n---']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.read(text)
