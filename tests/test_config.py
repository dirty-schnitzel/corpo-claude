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

    def team(self):
        """A bare `origin` whose `main` has no setup, a colleague's clone with `ab/dev` set up and pushed, and mine."""
        theirs = helper.Repo(self.tmp / "theirs", branch="main").with_origin()
        theirs.commit("First", {"a.txt": "a"})
        theirs.git("checkout", "--quiet", "-b", "ab/dev")
        helper.set_up(theirs, {"shared_branch": "ab/dev"})
        theirs.git("checkout", "--quiet", "-b", "ab-plan")
        theirs.git("push", "--quiet", "origin", "main", "ab/dev", "ab-plan")
        theirs.git("clone", "--quiet", "--branch", "main", str(self.tmp / "origin.git"), str(self.tmp / "mine"))
        return helper.Repo(self.tmp / "mine", make=False)

    def found(self, repo):
        return json.loads(self.corpo("config", "--json", cwd=repo.folder))["source"]

    def test_a_colleagues_own_shared_branch_is_not_my_setup(self):
        mine = self.team()
        said = self.corpo("config", cwd=mine.folder)
        self.assertIn("not set up", said)
        self.assertIn("a colleague may have a setup on the branch origin/ab/dev", said)
        self.assertNotIn("ab-plan", said)
        self.assertRegex(said, r'shared_branch +"dev"')
        self.assertIn("a colleague may have", self.corpo("check", "--no-fetch", cwd=mine.folder))
        self.assertIn("A colleague may have", self.corpo("gather", "--no-fetch", cwd=mine.folder))
        mine.git("branch", "ab/dev", "origin/ab/dev")               # it was mine, from my other computer
        self.assertIn("ab/dev", self.found(mine))

    def test_my_own_setup_beside_a_colleagues(self):
        mine = self.team()
        mine.git("config", "user.name", "tester")
        mine.git("config", "user.email", "tester@example.com")
        mine.git("checkout", "--quiet", "-b", "cd/dev")
        helper.set_up(mine, {"shared_branch": "cd/dev"})
        mine.git("checkout", "--quiet", "main")
        self.assertIn("on the branch cd/dev", self.found(mine))

    def test_two_shared_branches_that_differ_are_named_and_not_used(self):
        repo = helper.Repo(self.tmp / "p", branch="main")
        repo.commit("First")
        for name in ("one", "two"):
            repo.git("checkout", "--quiet", "-b", name, "main")
            helper.set_up(repo, {"shared_branch": name})
        repo.git("checkout", "--quiet", "main")
        said = self.corpo("config", cwd=repo.folder)
        self.assertIn("not set up", said)
        self.assertRegex(said, "the branches (one, two|two, one) each have one")

    def test_the_newest_copy_of_the_shared_branch_counts(self):
        repo = helper.Repo(self.tmp / "p").with_origin()
        helper.set_up(repo)
        repo.git("push", "--quiet", "origin", "dev")
        repo.commit("Not pushed", {".claude/corpo.json": '{"history": "NEW.md"}'})
        repo.git("checkout", "--quiet", "main")
        repo.git("reset", "--quiet", "--hard", repo.git("commit-tree", "-m", "empty", repo.git("mktree")))
        self.assertIn('"NEW.md"', self.corpo("config", cwd=repo.folder))
        repo.git("push", "--quiet", "origin", "dev")
        repo.git("branch", "--quiet", "-f", "dev", "dev~1")
        self.assertIn('"NEW.md"', self.corpo("config", cwd=repo.folder))

    def test_a_setup_that_git_does_not_hold_is_found_from_every_worktree(self):
        repo = helper.Repo(self.tmp / "p", branch="main")
        repo.commit("First", {".gitignore": ".claude/\n"})
        repo.write(**{".claude/corpo.json": '{"shared_branch": "main", "history": "MINE.md"}'})
        side = repo.worktree("side", "side")
        said = self.corpo("config", cwd=side.folder)
        self.assertIn("in the project's main folder, where git does not hold it", said)
        self.assertIn('"MINE.md"', said)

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
