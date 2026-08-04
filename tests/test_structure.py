import re
import unittest
from pathlib import Path


ROOT = Path(__file__).parents[1]


class StructureTest(unittest.TestCase):
    def test_skill_names_and_local_links(self):
        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(3, len(skills))
        for skill in skills:
            text = skill.read_text(encoding="utf-8")
            name = re.search(r"(?m)^name:\s*(.+)$", text)
            description = re.search(r"(?m)^description:\s*(.+)$", text)
            self.assertIsNotNone(name, skill)
            self.assertIsNotNone(description, skill)
            self.assertEqual(skill.parent.name, name.group(1).strip())
            self.assertLessEqual(len(description.group(1).strip()), 1024)
            self.assertLessEqual(len(text.splitlines()), 500)
            for target in re.findall(r"\]\((?!https?://)([^)#]+)", text):
                self.assertTrue((skill.parent / target).exists(), f"{skill}: missing {target}")

            metadata = skill.parent / "agents" / "openai.yaml"
            self.assertTrue(metadata.exists(), metadata)
            metadata_text = metadata.read_text(encoding="utf-8")
            values = {
                key: re.search(rf'(?m)^\s*{key}:\s*"([^"]+)"\s*$', metadata_text)
                for key in ("display_name", "short_description", "default_prompt")
            }
            for key, match in values.items():
                self.assertIsNotNone(match, f"{metadata}: missing quoted {key}")
            short_description = values["short_description"].group(1)
            default_prompt = values["default_prompt"].group(1)
            self.assertGreaterEqual(len(short_description), 25)
            self.assertLessEqual(len(short_description), 64)
            self.assertIn(f"${skill.parent.name}", default_prompt)


if __name__ == "__main__":
    unittest.main()
