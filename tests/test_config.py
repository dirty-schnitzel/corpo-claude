"""corpo config: the settings file with the defaults filled in, and its faults in plain words."""
import json
import unittest

import helper
from corpolib import config


class Parse(unittest.TestCase):
    def test_defaults_fill_what_the_file_leaves_out(self):
        values, own, errors = config.parse('{"shared_branch": "next", "limits": {"handoff_lines": 90}}')
        self.assertEqual(errors, [])
        self.assertEqual((values["shared_branch"], values["main_branch"]), ("next", "main"))
        self.assertEqual((values["limits"]["handoff_lines"], values["limits"]["handoff_chars"]), (90, 15000))
        self.assertEqual(own, {"shared_branch": "next", "limits": {"handoff_lines": 90}})
        self.assertEqual(config.DEFAULTS["limits"]["handoff_lines"], 150)

    def test_each_fault_is_named_and_its_default_used(self):
        for text, said in [
                ('{"shared_branch": ', "not valid JSON at line 1"),
                ("[1]", "must hold an object"),
                ('{"sharedbranch": "x"}', '"sharedbranch" is not a setting'),
                ('{"worktrees": "yes"}', '"worktrees" must be true/false, not a text'),
                ('{"limits": {"handoff_lines": true}}', '"limits.handoff_lines" must be a whole number, not true/false'),
                ('{"limits": {"handoff_lines": 0}}', "must be 1 or more"),
                ('{"limits": {"handoff_lines": 1.5}}', "must be a whole number"),
                ('{"limits": 5}', '"limits" must be an object, not a number'),
                ('{"roles": {"boss": {}}}', '"roles.boss" is not a setting'),
                ('{"roles": {"planner": {"effort": "huge"}}}', '"roles.planner.effort" is "huge"'),
                ('{"reports": "../other"}', "a path inside the project"),
                ('{"reports": "C:/other"}', "a path inside the project"),
                ('{"shared_branch": "a b"}', "no spaces"),
                ('{"main_branch": null}', '"main_branch" must be a text, not null'),
                ('{"version": 2}', "knows only version 1")]:
            with self.subTest(text=text):
                values, _, errors = config.parse(text)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(said, errors[0])
                self.assertEqual(values, config.DEFAULTS)


class Command(helper.Case):
    def test_without_a_file_the_defaults_are_printed(self):
        repo = helper.Repo(self.tmp / "p")
        self.assertIn("not set up", self.corpo("config", cwd=repo.folder))
        shown = json.loads(self.corpo("config", "--json", cwd=repo.folder))
        self.assertEqual(shown, {"found": False, "source": None, "errors": [], "settings": config.DEFAULTS})

    def test_the_file_is_found_from_a_folder_below(self):
        repo = helper.Repo(self.tmp / "p")
        repo.write(**{".claude/corpo.json": '\ufeff{"history": "docs/PAST.md"}', "src/a.txt": "a"})
        shown = json.loads(self.corpo("config", "--json", cwd=repo.folder / "src"))
        self.assertEqual((shown["found"], shown["settings"]["history"]), (True, "docs/PAST.md"))

    def test_a_broken_file_gives_exit_code_1_and_the_reason(self):
        repo = helper.Repo(self.tmp / "p")
        repo.write(**{".claude/corpo.json": '{"reports": 3}'})
        self.assertIn('FAULT in .claude/corpo.json: "reports" must be a text', self.corpo("config", cwd=repo.folder, code=1))

    def test_a_checkout_without_the_file_reads_the_shared_branch_that_the_file_names(self):
        repo = helper.Repo(self.tmp / "p", branch="old")
        repo.commit("First")
        repo.git("checkout", "--quiet", "-b", "integration")
        helper.set_up(repo, {"shared_branch": "integration", "history": "LOG.md"})
        repo.git("checkout", "--quiet", "-b", "side")
        repo.commit("Other", {".claude/corpo.json": '{"shared_branch": "integration", "history": "WRONG.md"}'})
        repo.git("checkout", "--quiet", "old")
        shown = json.loads(self.corpo("config", "--json", cwd=repo.folder))
        self.assertEqual(shown["settings"]["history"], "LOG.md")
        self.assertIn("integration", shown["source"])

    def test_a_setup_that_was_not_merged_is_mentioned_but_does_not_count(self):
        repo = helper.Repo(self.tmp / "p")
        repo.commit("First")
        repo.git("checkout", "--quiet", "-b", "setup")
        helper.set_up(repo, {"shared_branch": "dev"})
        repo.git("checkout", "--quiet", "dev")
        said = self.corpo("config", cwd=repo.folder)
        self.assertIn("not set up", said)
        self.assertIn("the branch setup has one", said)

    def test_outside_a_repository_one_sentence_and_exit_code_2(self):
        for command in ("config", "gather", "check", "stats"):
            said = self.corpo(command, cwd=self.tmp, code=2)
            self.assertIn("not inside a git repository", said)
            self.assertEqual(said.count("\n"), 1)

    def test_help_lists_every_command(self):
        said = self.corpo("--help", cwd=self.tmp)
        for command in ("gather", "check", "file-step", "stats", "config", "hook"):
            self.assertIn(f"  {command} ", said)
            self.corpo(command, "--help", cwd=self.tmp)
        self.assertIn("no command 'gahter'", self.corpo("gahter", cwd=self.tmp, code=2))


if __name__ == "__main__":
    unittest.main()
