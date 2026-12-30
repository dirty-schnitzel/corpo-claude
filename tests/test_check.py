"""corpo check: each fault is planted once and found, alone; a healthy project gives none."""
import json
import os
import time
import unittest

import helper

HOUR, DAY = helper.HOUR, 24 * helper.HOUR


class Check(helper.Case):
    def project(self, settings=None, ago=9 * DAY, **files):
        repo = helper.Repo(self.tmp / "p")
        helper.set_up(repo, settings, ago=ago, **files)
        return repo

    def codes(self, repo):
        shown = json.loads(self.corpo("check", "--json", cwd=repo.folder))
        self.found = shown["faults"] + shown["notes"]
        for f in self.found:
            self.assertTrue(all(f[key] for key in ("code", "severity", "subject", "message", "fix", "who")), f)
        return [f["code"] for f in self.found]

    def assertFault(self, repo, code, said, who=""):
        """Exactly this one fault, with `said` in its message."""
        self.assertEqual(self.codes(repo), [code], self.found)
        self.assertIn(said, self.found[0]["message"])
        self.assertIn(who, self.found[0]["who"])

    def test_a_healthy_project(self):
        repo = self.project(**{
            "src/login/form.py": "a\n", "PLAN-old.md": "# The old plan: DONE 2026-01-02\n",
            "PLAN-closed.md": helper.plan("closed", "a-deleted-branch", state="DONE 2026-02-02"),
            "PLAN-colleague.md": helper.plan("colleague", "theirs", Running="an executor in `../on their computer`"),
            "AREA-login.md": helper.area("login", Owns="`src/login`", Touches_plans="PLAN-search")}).with_origin()
        repo.git("push", "--quiet", "origin", "dev", "dev:theirs")
        repo.git("fetch", "--quiet", "origin")
        search = repo.worktree("search", "search")
        search.commit("Plan", {"PLAN-search.md": helper.plan(
            "search", "search", Code="`src/login/form.py`", Running="an executor in `../search` since 2026-03-02")}, ago=8 * HOUR)
        for n in range(5):                                  # a running session commits as it goes
            search.commit(f"Work {n}", {"src/login/form.py": f"{n}\n"}, ago=HOUR)
        self.assertEqual(self.codes(repo), [], getattr(self, "found", ""))
        self.assertEqual(self.corpo("check", cwd=search.folder), "no faults found\n")

    def test_not_set_up(self):
        repo = helper.Repo(self.tmp / "p")
        self.assertFault(repo, "not-set-up", "not set up", "/corpo:init")
        self.assertIn("[not-set-up] ", self.corpo("check", cwd=repo.folder))
        self.assertTrue(self.corpo("check", cwd=repo.folder).endswith("\n1 fault, 0 notes\n"))

    def test_config_broken(self):
        self.assertFault(self.project({"reprots": "x"}), "config-broken", '"reprots" is not a setting')

    def test_shared_branch_missing(self):
        self.assertFault(self.project({"shared_branch": "next"}), "shared-branch-missing", "`next`")

    def test_main_branch_missing(self):
        self.assertFault(self.project({"main_branch": "master"}), "main-branch-missing", "`master`", "/corpo:init")
        fresh = helper.Repo(self.tmp / "trunk only", branch="trunk")
        helper.set_up(fresh, {"shared_branch": "trunk", "main_branch": "trunk"})
        self.assertEqual(self.codes(fresh), [])

    def test_remote_missing(self):
        repo = self.project().with_origin()
        repo.git("push", "--quiet", "origin", "dev")
        self.assertEqual(self.codes(repo), [])
        repo.git("remote", "rename", "origin", "github")
        self.assertFault(repo, "remote-missing", "no remote `origin`, but `github`", "/corpo:init")
        repo.git("checkout", "--quiet", "main")
        repo.git("branch", "--quiet", "-D", "dev")
        self.assertFault(repo, "remote-missing", "no remote `origin`")      # one cause, one fault
        self.assertIn("(there is `github`)", self.corpo("gather", cwd=repo.folder))

    def test_a_claude_md_that_its_owner_keeps_out_of_git(self):
        repo = self.project()
        repo.git("rm", "--quiet", "--cached", "CLAUDE.md")
        repo.commit("Private", {".gitignore": "CLAUDE.md\n"})
        side = repo.worktree("side", "side")
        self.assertEqual(self.codes(repo), [])
        self.assertEqual(self.codes(side), [])
        repo.write(**{"CLAUDE.md": "# Mine\n"})
        self.assertEqual(self.codes(side), ["section-missing"] * 2)
        self.assertIn("in the main folder, where git does not hold it", self.found[0]["message"])

    def test_section_missing(self):
        repo = self.project(**{"CLAUDE.md": "# The project\n@HANDOFF.md\n"})
        self.assertFault(repo, "section-missing", "lacks the workflow's section", "/corpo:init")
        repo.commit("Break it", {"CLAUDE.md": helper.CLAUDE_MD.replace("@HANDOFF.md", "`@HANDOFF.md`")})
        self.assertFault(repo, "section-missing", "does not import `@HANDOFF.md`")
        repo.git("rm", "--quiet", "CLAUDE.md")
        repo.commit("Remove it")
        self.assertFault(repo, "section-missing", "There is no CLAUDE.md")

    def test_claude_md_over_limit(self):
        self.assertFault(self.project(**{"CLAUDE.md": helper.CLAUDE_MD + "x\n" * 200}), "claude-md-over-limit", "208 lines")

    def test_handoff(self):
        repo = self.project(**{"HANDOFF.md": "x\n" * 151})
        self.assertFault(repo, "handoff-over-limit", "151 lines", "/corpo:director")
        repo.commit("Many characters", {"HANDOFF.md": "\u00e4" * 15001})
        self.assertFault(repo, "handoff-over-limit", "15,001 characters")
        repo.commit("In bytes only", {"HANDOFF.md": "\u00e4" * 14999})
        self.assertEqual(self.codes(repo), [])
        repo.commit("A long row", {"HANDOFF.md": helper.HANDOFF + "| PLAN-a.md | " + "x" * 300 + " |\n"})
        self.assertFault(repo, "handoff-row-over-limit", "line 5")
        repo.git("rm", "--quiet", "HANDOFF.md")
        repo.commit("Remove it")
        self.assertFault(repo, "handoff-missing", "no HANDOFF.md")

    def test_no_block(self):
        self.assertFault(self.project(**{"PLAN-a.md": "# A\n"}), "no-block", "PLAN-a.md", "/corpo:manager PLAN-a.md")

    def test_block_malformed(self):
        repo = self.project(**{"PLAN-a.md": helper.plan("a", "dev", state="GOING WELL", leave_out=("Needs",))})
        self.assertFault(repo, "block-malformed", '"Needs" is missing; the "Plan" line names no known state')

    def test_block_over_limit(self):
        self.assertFault(self.project(**{"PLAN-a.md": helper.plan("a", "dev", Now="x" * 1800)}), "block-over-limit", "2,")

    def test_home_missing(self):
        repo = self.project(**{"PLAN-a.md": helper.plan("a", "nowhere")})
        self.assertFault(repo, "home-missing", "`nowhere`, which does not exist", "/corpo:manager PLAN-a.md")

    def test_an_area_of_a_setup_that_is_not_merged_yet_has_a_home(self):
        repo = helper.Repo(self.tmp / "p", branch="main")
        repo.commit("First", {"a.py": "1"})
        repo.git("branch", "dev")
        side = repo.worktree("setup", "corpo-setup")
        helper.set_up(side, **{"AREA-a.md": helper.area("a")})
        self.assertEqual(self.codes(side), [])
        repo.git("checkout", "--quiet", "dev")
        repo.git("merge", "--quiet", "corpo-setup")
        self.assertEqual(self.codes(repo), [])
        repo.git("rm", "--quiet", "AREA-a.md")
        repo.commit("Gone")
        side.commit("Changed", {"AREA-a.md": helper.area("a", Now="round 1")})
        self.assertEqual(self.codes(side), ["home-missing"])        # the setup has arrived, so this is a loss

    def test_stale_block_after_commits(self):
        repo = self.project()
        side = repo.worktree("a", "a")
        side.commit("Plan", {"PLAN-a.md": helper.plan("a", "a")}, ago=30 * HOUR)
        side.commit("Two", {"a.py": "1", "docs/plans/a/step-1.md": "r"}, ago=20 * HOUR)
        side.commit("Three", {"a.py": "2"}, ago=19 * HOUR)
        self.assertEqual(self.codes(repo), [])                                      # two commits are not enough
        side.commit("A report alone", {"docs/plans/a/step-2.md": "r"}, ago=18 * HOUR)
        side.commit("The plan's text, not its block", {"PLAN-a.md": helper.plan("a", "a", extra="more\n")}, ago=17 * HOUR)
        self.assertEqual(self.codes(repo), [])                                      # nor do papers count as work
        side.commit("Four", {"a.py": "3"}, ago=16 * HOUR)
        self.assertFault(repo, "stale-block", "got 3 commits of work", "/corpo:manager PLAN-a.md")
        side.commit("Bring it up to date", {"PLAN-a.md": helper.plan("a", "a", Now="step 2")})
        self.assertEqual(self.codes(repo), [])

    def test_stale_block_on_the_shared_branch_counts_only_the_plans_own_code(self):
        repo = self.project({"worktrees": False}, **{
            "PLAN-a.md": helper.plan("a", "dev", Code="`src/a`"), "PLAN-b.md": helper.plan("b", "dev", Code="`src/b`"),
            "PLAN-c.md": helper.plan("c", "dev")})
        for n in range(3):
            repo.commit(f"Work {n}", {"src/a/x.py": f"{n}"}, ago=DAY)
        self.assertFault(repo, "stale-block", "PLAN-a.md may be out of date")

    def test_stale_block_left_uncommitted(self):
        repo = self.project(**{"PLAN-a.md": helper.plan("a", "dev")})
        repo.write(**{"PLAN-a.md": helper.plan("a", "dev", Now="step 2")})
        self.assertEqual(self.codes(repo), [])
        then = time.time() - 3 * DAY
        os.utime(repo.folder / "PLAN-a.md", (then, then))
        self.assertFault(repo, "stale-block", "edited 3 days ago")

    def test_shared_folder(self):
        repo = self.project(**{"PLAN-a.md": helper.plan("a", "dev", Running="an executor in `.` since 2026-03-02")})
        self.assertFault(repo, "shared-folder", "main checkout")
        repo.commit("B", {"PLAN-a.md": helper.plan("a", "dev", Running="an executor in `../nowhere`")})
        self.assertFault(repo, "shared-folder", "`../nowhere`, which is no worktree")
        repo.commit("C", {"PLAN-a.md": helper.plan("a", "dev", Running="an executor since 2026-03-02")})
        self.assertFault(repo, "shared-folder", "names no folder")
        repo.worktree("work", "work")
        repo.commit("D", {"PLAN-a.md": helper.plan("a", "dev", Running="an executor in `../work`"),
                          "PLAN-b.md": helper.plan("b", "dev", Running=f"an executor in `{self.tmp / 'work'}`")})
        self.assertFault(repo, "shared-folder", "PLAN-a.md and PLAN-b.md both")
        repo.commit("One folder on purpose", {".claude/corpo.json": '{"worktrees": false}'})
        self.assertEqual(self.codes(repo), [])

    def test_area_overlap(self):
        repo = self.project(**{"src/login/form.py": "a\n", "AREA-login.md": helper.area("login", Owns="`src/login`"),
                               "PLAN-a.md": helper.plan("a", "dev", Code="`src/**/*.py`")})
        self.assertFault(repo, "area-overlap", "1 file or path that AREA-login.md owns (`src/login/form.py`)")
        self.assertEqual(self.found[0]["severity"], "note")
        self.assertIn("0 faults, 1 note", self.corpo("check", cwd=repo.folder))

    def test_a_checkout_without_the_setup_is_judged_by_the_shared_branch(self):
        repo = helper.Repo(self.tmp / "p")
        repo.commit("First")
        repo.git("branch", "old")
        helper.set_up(repo)
        repo.git("checkout", "--quiet", "old")
        self.assertEqual(self.codes(repo), [])


if __name__ == "__main__":
    unittest.main()
