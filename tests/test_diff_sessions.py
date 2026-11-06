import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT = (
    Path(__file__).parents[1]
    / "skills"
    / "qa-session-lead"
    / "scripts"
    / "diff_sessions.py"
)
SPEC = importlib.util.spec_from_file_location("diff_sessions", SCRIPT)
diff_sessions = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(diff_sessions)


class DiffSessionsTest(unittest.TestCase):
    def test_reports_result_and_coverage_changes(self):
        old = {
            "schema_version": 1,
            "coverage": {"tested": ["auth", "payments"]},
            "results": [
                {"id": "AUTH-LOCKOUT", "outcome": "fail", "severity": "S2", "layer": "app"},
                {"id": "PAY-TIMEOUT", "outcome": "fail", "severity": "S1", "layer": "backend"},
            ],
        }
        new = {
            "schema_version": 1,
            "coverage": {"tested": ["auth", "search"]},
            "results": [
                {"id": "AUTH-LOCKOUT", "outcome": "pass", "severity": "S2", "layer": "app"},
                {"id": "SEARCH-EMPTY", "outcome": "fail", "severity": "S3", "layer": "app"},
            ],
        }

        report = diff_sessions.compare(old, new)

        self.assertIn("SEARCH-EMPTY", report)
        self.assertIn("PAY-TIMEOUT", report)
        self.assertIn("outcome: fail → pass", report)
        self.assertIn("Coverage added\n- search", report)
        self.assertIn("Coverage no longer tested\n- payments", report)
        self.assertIn("Absence is not proof of resolution", report)

    def test_loads_json_front_matter(self):
        record = {"schema_version": 1, "coverage": {}, "results": []}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.md"
            path.write_text(f"---\n{json.dumps(record)}\n---\n# Session\n", encoding="utf-8")
            self.assertEqual(diff_sessions.load_record(path), record)

    def test_same_outcome_does_not_hide_weakened_expectation_or_role_change(self):
        old={'schema_version':1,'results':[{'id':'AUTH','outcome':'pass','scope':'browser','role':'admin','oracle':'Revoked tokens reject direct writes','evidence':[{'kind':'log','ref':'old.log','redacted':True,'producer':'api-runner'}]}]}
        new={'schema_version':1,'results':[{'id':'AUTH','outcome':'pass','scope':'browser','role':'viewer','oracle':'Button hidden','evidence':[{'kind':'log','ref':'new.log','redacted':True,'producer':'human-note'}]}]}
        report=diff_sessions.compare(old,new)
        self.assertIn('## Comparability changes',report)
        self.assertIn('Revoked tokens reject direct writes',report)
        self.assertIn('Button hidden',report)
        self.assertIn('role:',report)
        self.assertIn('evidence producers:',report)
        self.assertIn('## Changed results\n- None',report)


if __name__ == "__main__":
    unittest.main()

