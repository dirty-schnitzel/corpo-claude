"""What the skills, the templates and the tools must agree on."""
import re
import unittest

import helper
from corpolib import blocks, check, config, show

TEXTS = {path: path.read_text(encoding="utf-8") for folder in ("skills", "agents", "templates", "docs")
         for path in sorted((helper.PLUGIN / folder).rglob("*.md"))}


class Show(helper.Case):
    def test_prints_a_file_of_the_plugin_as_it_is(self):
        self.assertIn("templates/PLAN.md\n", self.corpo("show", cwd=self.tmp))
        for name in ("templates/PLAN.md", "templates/corpo.json"):
            self.assertEqual(self.corpo("show", name, cwd=self.tmp), (helper.PLUGIN / name).read_text(encoding="utf-8"))

    def test_prints_several_under_their_names(self):
        out = self.corpo("show", "templates/HISTORY.md", "templates/corpo.json", cwd=self.tmp)
        self.assertTrue(out.startswith("===== templates/HISTORY.md =====\n# History\n"))
        self.assertIn("\n\n===== templates/corpo.json =====\n{", out)
        self.assertNotIn("=====", self.corpo("show", "templates/HISTORY.md", "none.md", cwd=self.tmp, code=2))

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

    def test_what_the_setup_writes_is_what_the_check_wants(self):
        section, = re.findall(r"(?s)```\n(<!-- corpo:start -->.*?<!-- corpo:end -->)\n```",
                              TEXTS[helper.PLUGIN / "templates" / "claude-section.md"])
        self.assertTrue(check.IMPORT.search(check.without_code(section)))
        self.assertLess(section.count("\n") + 1, 40)
        for role in config.DEFAULTS["roles"]:
            self.assertIn(f"/corpo:{role}", section)
        values, own, errors = config.parse((helper.PLUGIN / "templates" / "corpo.json").read_text(encoding="utf-8"))
        self.assertEqual((errors, sorted(own)), ([], ["main_branch", "shared_branch", "version"]))

    def test_what_a_skill_prints_in_one_command_fits_into_the_shells_answer(self):
        """Claude Code cuts the output of a command at 30,000 characters and shows only its beginning."""
        for path, text in TEXTS.items():
            for names in re.findall(r"corpo show ((?:[\w.-]+/[\w./-]+ *)+)", text):
                size = sum(len((helper.PLUGIN / name).read_text(encoding="utf-8")) + 60 for name in names.split()
                           if (helper.PLUGIN / name).is_file())
                self.assertLess(size, 25000, f"{path.name}: {names}")

    def test_every_file_and_command_that_a_text_names_exists(self):
        from corpo import COMMANDS
        known = set(show.files())
        for path, text in TEXTS.items():
            for names in re.findall(r"corpo show ((?:[\w.-]+/[\w./-]+\s*)+)", text):
                for name in names.split():
                    self.assertTrue(name in known, f"{path.name} names {name}")
            for command in re.findall(r"`corpo ([\w-]+)", text):
                self.assertIn(command, COMMANDS, path.name)


if __name__ == "__main__":
    unittest.main()
