import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "tools/install.py"


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name) / "project with spaces"
        self.project.mkdir()

    def run_install(self, *args, code=0):
        result = subprocess.run([sys.executable, str(INSTALL), '--project', str(self.project), *args],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout) if code in (0, 1) else result

    def test_preview_does_not_create_anything(self):
        plan = self.run_install('--agent', 'codex')
        self.assertEqual(plan['mode'], 'preview')
        self.assertEqual([item['action'] for item in plan['skills']], ['add'] * 3)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_installed_workbench_starts_and_writes_starter(self):
        for agent, directory in [('codex', '.agents'), ('claude-code', '.claude'), ('opencode', '.agents')]:
            with self.subTest(agent=agent):
                report = self.run_install('--agent', agent, '--apply')
                expectation = 'unchanged' if agent == 'opencode' else 'installed'
                self.assertEqual([item['action'] for item in report['skills']], [expectation] * 3)
                skill = self.project / directory / 'skills/qa-session-lead'
                installed = skill / 'scripts/qa.py'
                starter = self.project / f'{agent}.json'
                subprocess.run([sys.executable, str(installed), 'init', '--out', str(starter)],
                               check=True, capture_output=True)
                self.assertEqual(json.loads(starter.read_text())['schema_version'], 1)
                self.assertTrue((skill / 'scripts/junit_import.py').is_file())
                self.assertTrue((skill / 'scripts/evidence_audit.py').is_file())
                self.assertFalse((skill / 'scripts/README.tmp').exists())

    def test_filter_does_not_install_unselected_skills(self):
        result = self.run_install('--agent', 'claude-code', '--skill', 'qa-issue-report', '--apply')
        self.assertEqual([item['skill'] for item in result['skills']], ['qa-issue-report'])
        self.assertEqual(sorted(p.name for p in (self.project / '.claude/skills').iterdir()), ['qa-issue-report'])

    def test_conflict_refuses_entire_apply_and_preserves_custom_file(self):
        conflict = self.project / '.agents/skills/qa-session-lead'
        conflict.mkdir(parents=True)
        file = conflict / 'SKILL.md'
        file.write_bytes(b'my local edits')
        result = self.run_install('--agent', 'codex', '--apply', code=1)
        self.assertTrue(result['preflight_conflict'])
        self.assertEqual(file.read_bytes(), b'my local edits')
        self.assertFalse((conflict.parent / 'qa-issue-report').exists())

    def test_extra_files_are_not_modified(self):
        self.run_install('--agent', 'codex', '--apply')
        custom = self.project / '.agents/skills/qa-issue-report/custom.md'
        custom.write_bytes(b'my notes')
        result = self.run_install('--agent', 'codex', '--apply')
        self.assertEqual([item['action'] for item in result['skills']], ['unchanged'] * 3)
        self.assertEqual(custom.read_bytes(), b'my notes')

    def test_target_symlink_does_not_write_to_off_tree_directory(self):
        off_tree = self.project.parent / 'outside'
        off_tree.mkdir()
        try:
            (self.project / '.agents').symlink_to(off_tree, target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest('directory symlinks unavailable')
        failure = self.run_install('--agent', 'codex', '--apply', code=2)
        self.assertIn('link or reparse point', failure.stderr)
        self.assertEqual(list(off_tree.iterdir()), [])

    def test_missing_project_is_not_created(self):
        self.project.rmdir()
        self.run_install('--agent', 'codex', '--apply', code=2)
        self.assertFalse(self.project.exists())


if __name__ == '__main__':
    unittest.main()
