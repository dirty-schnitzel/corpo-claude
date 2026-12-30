"""corpo config: the settings file with the defaults filled in, and its faults in plain words."""
import json
import unittest

import helper
from corpolib import config, gitio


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
        self.assertEqual((shown["found"], shown["source"], shown["errors"], shown["yours"]), (False, None, [], None))
        self.assertEqual(shown["settings"], config.DEFAULTS)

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

    def clone(self, *options, email="me@example.com", shared="dev", name="mine"):
        """A clone of a repository in which Alice set `shared` up."""
        if not (self.tmp / "origin.git").exists():
            alice = helper.Repo(self.tmp / "alice", branch="main").with_origin()
            alice.git("config", "user.name", "Alice")
            alice.git("config", "user.email", "alice@example.com")
            alice.commit("First", {"a.txt": "a"})
            alice.git("checkout", "--quiet", "-b", shared)
            helper.set_up(alice, {"shared_branch": shared})
            alice.git("push", "--quiet", "origin", "main", shared)
        repo = helper.Repo(self.tmp / name)
        repo.git("remote", "add", "origin", str(self.tmp / "origin.git"))
        repo.git("fetch", "--quiet", "origin")
        repo.git("config", "user.name", "Me")
        repo.git("config", "user.email", email)
        repo.git("checkout", "--quiet", *(options or ("-b", "main", "origin/main")))
        return repo

    def whose(self, repo):
        shown = json.loads(self.corpo("config", "--json", cwd=repo.folder))
        self.assertTrue(shown["found"])
        return shown["yours"], shown["written_by"]

    def test_a_setup_that_a_clone_brought_along_is_a_colleagues(self):
        mine = self.clone()
        self.assertEqual(self.whose(mine), (False, ["Alice"]))
        for command in ("config", "gather", "check"):
            said = self.corpo(command, cwd=mine.folder)
            self.assertIn("This setup was written by Alice, not by you", said, command)
            self.assertIn("ask the user once", said, command)
        self.assertIn("[setup-of-another] (note)", said)
        mine.git("checkout", "--quiet", "-b", "dev", "origin/dev")
        mine.commit("Not about the setup", {"b.txt": "b"})
        self.assertEqual(self.whose(mine), (False, ["Alice"]))
        mine.commit("Handoff", {"HANDOFF.md": "# Ours\n"})             # they said yes: from now on it is theirs too
        mine.git("checkout", "--quiet", "main")
        self.assertEqual(self.whose(mine), (True, []))
        self.assertNotIn("WHOSE SETUP", self.corpo("config", cwd=mine.folder))

    def test_a_colleagues_own_branch_that_came_into_this_clone(self):
        on_a_branch_from_it = self.clone("-b", "fix", "origin/al/dev", shared="al/dev", name="one")
        self.assertEqual(self.whose(on_a_branch_from_it), (False, ["Alice"]))
        left_behind = self.clone(name="two")
        left_behind.git("branch", "--quiet", "al/dev", "origin/al/dev")
        self.assertEqual(self.whose(left_behind), (False, ["Alice"]))

    def test_a_commit_on_a_side_branch_that_only_touches_the_files_changes_nothing(self):
        mine = self.clone("-b", "fix", "origin/dev")
        name = mine.folder / ".claude" / "corpo.json"
        mine.commit("Line ends", {".claude/corpo.json": name.read_text("utf-8").replace("\n", "") + "\r\n",
                                  "HANDOFF.md": helper.HANDOFF.replace("\n", "\r\n")})
        self.assertEqual(self.whose(mine), (False, ["Alice"]))

    def test_my_own_setup_in_another_clone_is_mine_whatever_the_case_of_the_address(self):
        self.assertEqual(self.whose(self.clone(email="ALICE@Example.com")), (True, []))

    def test_without_an_address_nothing_is_guessed(self):
        repo = self.clone()
        repo.git("config", "--unset", "user.email")
        self.assertEqual(self.whose(repo), (None, ["Alice"]))
        self.assertIn("Whether that is this user cannot be told", self.corpo("config", cwd=repo.folder))

    def test_my_own_setup_wins_over_a_colleagues_dev(self):
        mine = self.clone("-b", "corpo-setup", "origin/dev")
        mine.write(**{".claude/corpo.json": '{"shared_branch": "me/dev"}'})
        mine.git("branch", "me/dev", "origin/dev")
        self.assertEqual(self.whose(mine), (False, ["Alice"]))          # not committed yet
        mine.git("commit", "--quiet", "-am", "My setup")
        self.assertEqual(self.whose(mine), (True, []))                  # not merged yet
        mine.git("branch", "--quiet", "-f", "me/dev")
        mine.git("checkout", "--quiet", "-b", "main", "origin/main")
        self.assertIn("me/dev", self.found(mine))
        self.assertEqual(self.whose(mine), (True, []))

    def test_no_push_is_said_and_only_true_or_false(self):
        repo = helper.Repo(self.tmp / "p")
        helper.set_up(repo, {"push": False})
        self.assertIn("NO PUSH", self.corpo("config", cwd=repo.folder))
        repo.write(**{".claude/corpo.json": '{"push": "no"}'})
        self.assertIn('"push" must be true/false', self.corpo("config", cwd=repo.folder, code=1))

    def place(self, folder):
        shown = json.loads(self.corpo("config", "--json", cwd=folder))
        main = shown["main_folder"]
        return main and gitio.same_folder(main, self.tmp / "p") or main, shown["layout_supported"]

    def test_the_main_folder(self):
        repo = helper.Repo(self.tmp / "p", branch="main")
        repo.commit("First", {"src/a.txt": "a"})
        side = repo.worktree("side", "side")
        for folder in (repo.folder, repo.folder / "src", side.folder):
            self.assertEqual(self.place(folder), (True, True))
        self.assertIn("The main folder: ", self.corpo("config", cwd=side.folder))

    def test_the_main_folder_of_a_submodule(self):
        source = helper.Repo(self.tmp / "source", branch="main")
        source.commit("First", {"a.txt": "a"})
        outer = helper.Repo(self.tmp / "outer", branch="main")
        outer.git("-c", "protocol.file.allow=always", "submodule", "--quiet", "add", str(source.folder), "sub")
        (outer.folder / "sub" / ".claude").mkdir()
        (outer.folder / "sub" / ".claude" / "corpo.json").write_text('{"history": "MINE.md"}', "utf-8")
        inner = helper.Repo(outer.folder / "sub", make=False)
        side = inner.worktree("../side", "side")
        for folder in (inner.folder, side.folder):
            shown = json.loads(self.corpo("config", "--json", cwd=folder))
            self.assertTrue(gitio.same_folder(shown["main_folder"], inner.folder), shown["main_folder"])
            self.assertEqual((shown["layout_supported"], shown["settings"]["history"]), (True, "MINE.md"))
        self.assertRegex(self.corpo("gather", "--no-fetch", cwd=side.folder), r"### `main` in `[^`]*outer/sub` \(the main")

    def test_a_layout_that_is_not_supported_is_said(self):
        apart = helper.Repo(self.tmp / "apart")
        apart.git("init", "--quiet", "--separate-git-dir", str(self.tmp / "store"))
        apart.commit("First", {"a.txt": "a"})
        apart.write(**{".claude/settings.json": "{}\n"})
        bare = self.tmp / "bare.git"
        apart.git("clone", "--quiet", "--bare", str(apart.folder), str(bare))
        apart.git("-C", str(bare), "worktree", "add", "--quiet", str(self.tmp / "tree"), "dev")
        for folder in (apart.folder, apart.worktree("side", "side").folder, self.tmp / "tree"):
            for command in ("config", "gather", "check", "survey"):
                self.assertIn("this layout is not supported" if command != "check" else "[layout-unsupported]",
                              self.corpo(command, cwd=folder), f"{command} in {folder}")
        self.assertIn(".claude/settings.json: 1 line, NOT TRACKED by git", self.corpo("survey", cwd=apart.folder))
        said = self.corpo("survey", cwd=self.tmp / "side")
        self.assertIn("The user's main folder cannot be told from here", said)
        self.assertNotIn("`store`", self.corpo("gather", "--no-fetch", cwd=apart.folder))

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
