"""What the skills, the templates and the tools must agree on."""
import re
import unittest

import helper
from corpolib import blocks, config, show

TEXTS = {path: path.read_text(encoding="utf-8") for folder in ("skills", "agents", "templates", "docs")
         for path in sorted((helper.PLUGIN / folder).rglob("*.md"))}


class Show(helper.Case):
    def test_prints_a_file_of_the_plugin_as_it_is(self):
        self.assertIn("templates/PLAN.md\n", self.corpo("show", cwd=self.tmp))
        self.assertEqual(self.corpo("show", "templates/PLAN.md", cwd=self.tmp),
                         (helper.PLUGIN / "templates" / "PLAN.md").read_text(encoding="utf-8"))

    def test_prints_nothing_else(self):
        for name in ("templates/none.md", "../../README.md", "templates/../tools/corpo.py", "tools/corpo.py"):
            self.assertIn("has no file", self.corpo("show", name, cwd=self.tmp, code=2))


class Agreement(unittest.TestCase):
    def test_the_templates_of_the_blocks_have_the_fields_the_tools_read(self):
        checked = []
        for path, text in TEXTS.items():
            for block in re.findall(r"(?s)```\n(<!-- status.*?<!-- /status -->)\n```", text):
                is_area = "**Area:**" in block
                read = blocks.find(block, "AREA-x.md" if is_area else "PLAN-x.md")
                self.assertEqual(tuple(read.fields), blocks.AREA_FIELDS if is_area else blocks.PLAN_FIELDS, path)
                checked.append(path.name)
        self.assertEqual(checked, ["status-block-area.md", "status-block-plan.md"])

    def test_the_plans_and_areas_of_the_example_have_a_faultless_block(self):
        limit = config.DEFAULTS["limits"]["status_block_chars"]
        examples = {path: text for path, text in TEXTS.items()
                    if "docs" in path.relative_to(helper.PLUGIN).parts and blocks.is_plan_file(path.name)}
        self.assertTrue(examples)
        for path, text in examples.items():
            block = blocks.find(text, path.name)
            self.assertEqual(block.faults, [], path.name)
            self.assertEqual(f"{'AREA' if block.is_area else 'PLAN'}-{block.topic}.md", path.name)
            self.assertLess(len(block.text), limit, path.name)

    def test_every_file_and_command_that_a_text_names_exists(self):
        from corpo import COMMANDS
        known = set(show.files())
        for path, text in TEXTS.items():
            for name in re.findall(r"corpo show ([\w./-]+)", text):
                self.assertTrue(name in known, f"{path.name} names {name}")
            for command in re.findall(r"`corpo ([\w-]+)", text):
                self.assertIn(command, COMMANDS, path.name)


if __name__ == "__main__":
    unittest.main()
