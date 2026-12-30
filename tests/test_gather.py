"""corpo gather: git's facts are right, and every block is read from its home and from nowhere else."""
import unittest

import helper

DAY = 24 * helper.HOUR


class Gather(helper.Case):
    def section(self, text, start, end="\n### "):
        """The part of the output that begins with `start`."""
        self.assertIn(start, text)
        part = text[text.index(start) + len(start):]
        return start + part[:part.index(end)] if end in part else start + part

    def test_three_worktrees_and_a_stale_plan_copy(self):
        """The main checkout on `dev`, the branch `search` with its live plan, and `export`, made while the plan was
        in an older state and holding that old copy still."""
        main = helper.Repo(self.tmp / "the project").with_origin()
        helper.set_up(main, ago=9 * DAY, **{
            "src/search/index.py": "a\n", "src/login/form.py": "a\n",
            "PLAN-search.md": helper.plan("search", "search", Now="THE OLD STATE", Updated="2026-03-01 09:00"),
            "AREA-login.md": helper.area("login", Owns="`src/login/**`, `docs/login.md`")})
        main.git("push", "--quiet", "origin", "dev")
        export = main.worktree("export", "export")
        search = main.worktree("search tree", "search")

        search.commit("Update the plan", {"PLAN-search.md": helper.plan(
            "search", "search", Now="THE PRESENT STATE", Code="`src/search`, `src/login/form.py`, `src/login/later.py`",
            Updated="2026-03-04 09:00")}, ago=5 * DAY)
        search.git("push", "--quiet", "origin", "search")
        search.commit("Work 1", {"src/search/index.py": "b\n", "src/login/new.py": "n\n"}, ago=3 * DAY)
        search.commit("Work 2", {"src/search/rank.py": "c\n"}, ago=2 * DAY)
        search.write(**{"src/search/half.py": "h\n", "a b.txt": "x"})
        export.commit("Add the export plan", {"PLAN-export.md": helper.plan("export", "export")}, ago=4 * DAY)
        main.commit("A note", {"notes.md": "n\n"}, ago=DAY)
        main.git("push", "--quiet", "origin", "dev")
        main.commit("Not pushed yet", {"notes.md": "m\n"})

        said = self.corpo("gather", cwd=main.folder)
        self.assertNotIn("WARNING", said)

        trees = self.section(said, "## Worktrees", "\n## ")
        self.assertEqual(trees.count("\n### "), 3)
        self.assertIn("(the main checkout) (you are here)\nuncommitted files: 0 | unpushed commits: 1 | "
                      "against origin/dev: 1 ahead, 0 behind", self.section(trees, "### `dev`"))
        self.assertIn("uncommitted files: 2 | unpushed commits: 2 | against origin/dev: 3 ahead, 1 behind",
                      self.section(trees, "### `search`"))
        self.assertIn("Work 2", self.section(trees, "### `search`"))
        self.assertIn("uncommitted files: 0 | unpushed commits: 1 (the branch is not on origin) | "
                      "against origin/dev: 1 ahead, 1 behind", self.section(trees, "### `export`"))

        plan = self.section(said, "### PLAN-search.md")
        self.assertIn("THE PRESENT STATE", plan)
        self.assertNotIn("THE OLD STATE", said)
        self.assertIn("search tree` (branch `search`)", plan)
        self.assertIn("commits on that branch since then: 2 | uncommitted edits: no", plan)
        copies = [line for line in plan.splitlines() if line.startswith("- another copy")]
        self.assertEqual(len(copies), 2)
        for line, folder in zip(copies, ("/the project`", "/export`")):
            self.assertIn(folder, line)
            self.assertIn("OLDER, do not read it", line)
            self.assertIn("updated 2026-03-01 09:00", line)
        self.assertEqual(said.count("### PLAN-"), 2)
        self.assertNotIn("HOME NOT FOUND", said)

        area = self.section(said, "### AREA-login.md", "\n## Plan and area files")
        self.assertIn("/the project` (branch `dev`)", area)
        self.assertRegex(area, r"- the same copy in \S.*/export` \(branch `export`\), .*/search tree` \(branch `search`\)")

        meets = self.section(said, "## Areas and plans", "\n## ")
        self.assertIn("PLAN-search.md and AREA-login.md (NEITHER BLOCK NAMES THE OTHER)", meets)
        self.assertIn("the plan's Code line: 2 files or paths: `src/login/form.py`, `src/login/later.py`", meets)
        self.assertIn("1 file: `src/login/new.py`", meets)
        self.assertNotIn("PLAN-export.md", meets)

        # The same picture from another folder of the repository, and from a folder below its top.
        again = self.corpo("gather", "--no-fetch", cwd=search.folder / "src")
        self.assertIn("THE PRESENT STATE", again)
        self.assertIn("HANDOFF.md on `origin/dev`: 4 lines (limit 150), 38 characters (limit 15,000)", again)
        self.assertIn("this folder has the same copy", again)

    def test_a_plan_whose_home_no_folder_has_checked_out(self):
        repo = helper.Repo(self.tmp / "p").with_origin()
        helper.set_up(repo, ago=5 * DAY, **{"PLAN-a.md": helper.plan("a", "a", Now="OLD"),
                                           "PLAN-gone.md": helper.plan("gone", "gone", Now="ORPHAN")})
        repo.git("checkout", "--quiet", "-b", "a")
        repo.commit("Go on", {"PLAN-a.md": helper.plan("a", "a", Now="LIVE"), "PLAN-b.md": helper.plan(
            "b", "a", Now="ONLY ON ITS BRANCH")}, ago=4 * DAY)
        repo.git("push", "--quiet", "origin", "a")
        repo.git("checkout", "--quiet", "dev")
        repo.git("branch", "--quiet", "-D", "a")
        said = self.corpo("gather", cwd=repo.folder)
        self.assertIn("read from the branch `origin/a` (no folder here has it checked out)", said)
        for text, times in (("LIVE", 1), ("ONLY ON ITS BRANCH", 1), ("OLD\n", 0), ("ORPHAN", 1)):
            self.assertEqual(said.count(text), times, text)
        self.assertIn("### PLAN-gone.md  (HOME NOT FOUND: its Home line names the branch `gone`, which does not exist; "
                      "this is the only copy)", said)

    def test_a_folder_behind_the_remote_does_not_pass_its_old_copy_for_the_present_one(self):
        repo = helper.Repo(self.tmp / "p").with_origin()
        helper.set_up(repo, ago=5 * DAY, **{"AREA-x.md": helper.area("x", Now="OLD ROUND")})
        repo.commit("New round", {"AREA-x.md": helper.area("x", Now="NEW ROUND"), "HANDOFF.md": "# Now \u00e4\u00f6\n"})
        repo.git("push", "--quiet", "origin", "dev")
        repo.git("reset", "--quiet", "--hard", "HEAD~1")
        said = self.corpo("gather", cwd=repo.folder)
        self.assertIn("NEW ROUND", said)
        self.assertNotIn("OLD ROUND", said)
        self.assertIn("read from the branch `origin/dev` (its folder here is behind)", said)
        self.assertIn("unpushed commits: 0, 1 on origin not pulled", said)
        self.assertIn("1 line (limit 150), 9 characters", said)             # characters, not the 11 bytes
        self.assertIn("THIS FOLDER'S COPY DIFFERS", said)

    def test_the_newest_handoff_counts_pushed_or_not(self):
        repo = helper.Repo(self.tmp / "p").with_origin()
        helper.set_up(repo, ago=5 * DAY)
        repo.git("push", "--quiet", "origin", "dev")
        repo.commit("Newer", {"HANDOFF.md": "# Newer\n"}, ago=3 * DAY)
        side = repo.worktree("side", "side", "origin/dev")
        said = self.corpo("gather", cwd=repo.folder)
        self.assertIn("compared with as `origin/dev`. Here it is 1 commit ahead, not pushed.", said)
        self.assertIn("HANDOFF.md on `dev`: 1 line", said)
        self.assertIn("this folder has the same copy", said)
        self.assertIn("THIS FOLDER'S COPY DIFFERS: read `git show dev:HANDOFF.md`", self.corpo("gather", cwd=side.folder))
        side.commit("Another session's", {"HANDOFF.md": "# The newest\n"}, ago=DAY)
        side.git("push", "--quiet", "origin", "side:dev")
        said = self.corpo("gather", cwd=repo.folder)                # both went on: the copy that was changed last
        self.assertIn("1 commit ahead, not pushed, and 1 behind.", said)
        self.assertIn("read `git show origin/dev:HANDOFF.md`", said)

    def test_after_a_merge_the_newer_of_two_homes_counts(self):
        repo = helper.Repo(self.tmp / "p")
        helper.set_up(repo, ago=5 * DAY, **{"PLAN-a.md": helper.plan("a", "a", Now="ON THE SIDE BRANCH")})
        repo.worktree("a", "a")
        repo.commit("Close the plan", {"PLAN-a.md": helper.plan("a", "dev", state="DONE 2026-03-09", Now="CLOSED")})
        said = self.corpo("gather", cwd=repo.folder)
        self.assertIn("CLOSED", said)
        self.assertNotIn("ON THE SIDE BRANCH", said)

    def test_a_plan_finished_long_ago_takes_one_line(self):
        repo = helper.Repo(self.tmp / "p")
        helper.set_up(repo, ago=30 * DAY, **{
            "PLAN-a.md": helper.plan("a", "gone", state="DONE 2026-03-09"),
            "PLAN-b.md": helper.plan("b", "dev", state="DONE 2026-03-09")})
        self.assertIn("### PLAN-b.md: DONE, last changed", self.corpo("gather", cwd=repo.folder))
        self.assertIn("**Plan:** b - DONE", self.corpo("gather", "--all", cwd=repo.folder))

    def test_line_endings_changed_by_git_are_no_difference(self):
        repo = helper.Repo(self.tmp / "p")
        text = helper.plan("a", "a")
        helper.set_up(repo, **{"PLAN-a.md": text})
        repo.worktree("a", "a")
        repo.write(**{"PLAN-a.md": text.replace("\n", "\r\n")})
        self.assertIn("/p` (branch `dev`): the same text, with uncommitted edits", self.corpo("gather", cwd=repo.folder))

    def test_files_without_a_block_are_listed(self):
        repo = helper.Repo(self.tmp / "p")
        helper.set_up(repo, **{"PLAN-new.md": "# New\n", "PLAN-old.md": "# Old, DONE\n"})
        said = self.section(self.corpo("gather", cwd=repo.folder), "without a status block", "\n## ")
        self.assertRegex(said, r"PLAN-new\.md in .*: NOT marked as finished")
        self.assertRegex(said, r"PLAN-old\.md in .*: says at its top that it is finished")

    def test_strange_repositories(self):
        fresh = helper.Repo(self.tmp / "fresh", branch="main")
        said = self.corpo("gather", cwd=fresh.folder)
        for part in ("no commit yet", "no remote named `origin`", "shared branch `dev` does not exist", "not set up"):
            self.assertIn(part, said)

        detached = helper.Repo(self.tmp / "detached")
        helper.set_up(detached, **{"PLAN-a.md": helper.plan("a", "dev")})
        detached.git("checkout", "--quiet", "--detach")
        said = self.corpo("gather", cwd=detached.folder)
        self.assertIn("### `no branch, detached at ", said)
        self.assertIn("read from the branch `dev`", said)
        self.assertNotIn("HOME NOT FOUND", said)

        lost = helper.Repo(self.tmp / "lost").with_origin()
        helper.set_up(lost)
        lost.git("remote", "set-url", "origin", str(self.tmp / "nowhere"))
        tree = lost.worktree("removed", "removed")
        helper.remove(tree.folder)
        said = self.corpo("gather", cwd=lost.folder)
        self.assertIn("WARNING: `git fetch origin` failed", said)
        self.assertIn("The folder is gone", said)

    def test_a_bare_repository_with_worktrees(self):
        first = helper.Repo(self.tmp / "first").with_origin()
        helper.set_up(first, **{"PLAN-a.md": helper.plan("a", "dev")})
        first.git("push", "--quiet", "origin", "dev")
        bare = helper.Repo(self.tmp / "origin.git", make=False)
        bare.git("worktree", "add", "--quiet", str(self.tmp / "tree"), "dev")
        said = self.corpo("gather", cwd=self.tmp / "tree")
        self.assertIn("/tree` (you are here)", said)
        self.assertNotIn("the main checkout", said)


class NoPush(helper.Case):
    def test_a_project_that_does_not_push_is_compared_with_its_own_shared_branch(self):
        repo = helper.Repo(self.tmp / "p").with_origin()
        helper.set_up(repo, {"push": False})
        repo.git("push", "--quiet", "origin", "dev")
        repo.commit("Here only", {"HANDOFF.md": "# Newer\n"})
        repo.worktree("side", "side")
        out = self.corpo("gather", cwd=repo.folder)
        self.assertIn("compared with as `dev`", out)
        self.assertIn("commit and never push", out)
        self.assertIn("nothing is pushed here | against dev: 0 ahead, 0 behind", out)
        self.assertNotIn("not on origin", out)


if __name__ == "__main__":
    unittest.main()
