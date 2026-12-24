import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/qa-session-lead/scripts'))
import qa  # noqa: E402


def profile(**check):
    item = {'id': 'C1', 'title': 'Login works', 'scope': 'api', 'critical': True,
            'method': 'external', 'oracle': 'expected response'}
    item.update(check)
    return {'schema_version': 1, 'project': 'p', 'root': '.', 'build': 'b', 'environment': 'local',
            'rollback': {'verified': False}, 'checks': [item]}


class ProfileErrorTests(unittest.TestCase):
    def test_unknown_scope_names_the_check_and_allowed_values(self):
        with self.assertRaises(ValueError) as caught:
            qa.validate_profile(profile(scope='ui'))
        message = str(caught.exception)
        self.assertIn("C1: unknown scope 'ui'", message)
        self.assertIn('browser', message)
        self.assertIn('custom:<name>', message)

    def test_non_string_title_is_reported_on_its_own(self):
        with self.assertRaises(ValueError) as caught:
            qa.validate_profile(profile(title=['Login']))
        self.assertEqual('C1: title must be a string', str(caught.exception))

    def test_custom_scope_is_still_accepted(self):
        qa.validate_profile(profile(scope='custom:kiosk-printer'))


if __name__ == '__main__':
    unittest.main()
