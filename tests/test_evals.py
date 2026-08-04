import json
import unittest
from pathlib import Path


ROOT = Path(__file__).parents[1]


class EvalCasesTest(unittest.TestCase):
    def test_cases_cover_trigger_boundaries(self):
        eval_files = sorted((ROOT / "skills").glob("*/evals/evals.json"))
        self.assertEqual(3, len(eval_files))
        all_ids = set()

        for eval_file in eval_files:
            data = json.loads(eval_file.read_text(encoding="utf-8"))
            skill_name = eval_file.parents[1].name
            self.assertEqual(skill_name, data["skill_name"])
            self.assertGreaterEqual(len(data["evals"]), 6)

            trigger_values = set()
            for case in data["evals"]:
                self.assertNotIn(case["id"], all_ids)
                all_ids.add(case["id"])
                self.assertTrue(case["prompt"])
                self.assertTrue(case["assertions"])
                self.assertIsInstance(case["should_trigger"], bool)
                trigger_values.add(case["should_trigger"])

            self.assertEqual({True, False}, trigger_values, skill_name)


if __name__ == "__main__":
    unittest.main()
