"""corpo survey: the counts that a setup rests on, and that looking changes nothing."""
import datetime
import unittest

import helper
from corpolib import survey

DAY = 24 * helper.HOUR


class Survey(helper.Case):
    def setUp(self):
        super().setUp()
        self.repo = helper.Repo(self.tmp / "p", branch="main")

    def line(self, text, part):
        found = [line.strip() for line in text.splitlines() if part in line]
        self.assertTrue(found, f"no line with {part!r} in:\n{text}")
        return found[0]

    def test_counts_people_folders_and_what_was_taken_back(self):
        repo = self.repo
        repo.commit("Long ago", {"old/a.py": "1"}, ago=900 * DAY)
        repo.commit("Search", {"src/search/a.py": "1", "src/search/b.py": "1", "README.md": "x"}, ago=500 * DAY)
        repo.commit("Search again (#7)", {"src/search/a.py": "2"}, ago=490 * DAY)
        repo.commit('Revert "Search again"', {"src/search/a.py": "1"}, ago=480 * DAY)
        repo.git("config", "user.name", "dependabot[bot]")
        repo.commit("Bump", {"package.json": "{}"}, ago=470 * DAY)
        out = self.corpo("survey", cwd=repo.folder / "src")
        self.assertIn("5 tracked files", out)
        self.assertIn("5 commits in all", out)
        self.assertIn("3 commits by people", out)
        self.assertIn(", 1 by bots", out)
        work = out.split("## Where the work was")[1].split("## Branches")[0]
        self.assertEqual(self.line(work, "src/search/"), "3  src/search/")
        self.assertEqual(self.line(work, "src/search/a.py"), "3  src/search/a.py")
        self.assertNotIn("old/", work)
        self.assertNotIn("three levels", work)
        self.assertIn('Revert "Search again"', work.split("Taken back:")[1])
        self.assertIn("1 name a pull request", out)
        self.assertIn("Tests and builds: package.json", out)
        self.assertIn("4 commits by people", self.corpo("survey", "--months", "36", cwd=repo.folder))

    def test_the_files_for_agents(self):
        repo = self.repo
        repo.commit("First", {"AGENTS.md": "a\nb\n", ".gitignore": ".claude/*\n", "docs/PLAN-x.md": "x\n", "b.py": "1"})
        self.assertIn("add it with `git add -f`: .claude/corpo.json, .claude/settings.json,",
                      self.corpo("survey", cwd=repo.folder))
        repo.write(**{".claude/settings.json": "{}\n", ".claude/rules/api.md": "x\n"})
        tree = repo.worktree("tree", "tree")
        for folder in (repo.folder, tree.folder):               # never to be forced: the merge would destroy it
            out = self.corpo("survey", cwd=folder)
            self.assertIn(".claude/settings.json: 1 line, NOT TRACKED by git", out)
            self.assertIn(".claude/rules/api.md: 1 line, NOT TRACKED by git", out)
            self.assertIn("a setup must not commit a file of that name", out)
            self.assertIn("add it with `git add -f`: .claude/corpo.json, .claude/rules/a.md", out)
        repo.write(**{"to": "AGENTS.md"})                   # a link, as git keeps it, also where links cannot be made
        repo.git("update-index", "--add", "--cacheinfo", f"120000,{repo.git('hash-object', '-w', 'to')},CLAUDE.md")
        repo.git("commit", "--quiet", "-m", "Link")
        repo.write(**{"CLAUDE.local.md": "mine\n"})
        out = self.corpo("survey", cwd=repo.folder)
        self.assertEqual(self.line(out, "  AGENTS.md:"), "AGENTS.md: 2 lines")
        self.assertEqual(self.line(out, "  CLAUDE.md:"), "CLAUDE.md: a symbolic link to AGENTS.md")
        self.assertEqual(self.line(out, "CLAUDE.local.md"), "CLAUDE.local.md: 1 line, NOT TRACKED by git")
        self.assertIn("docs/PLAN-x.md: 1 line", out)
        self.assertNotIn("not ignored yet", out)

    def test_what_runs_at_a_commit(self):
        repo = self.repo
        repo.commit("First", {"a.py": "1", "package.json": "{}"})
        self.assertIn("Commit hooks: none\n", self.corpo("survey", cwd=repo.folder))
        hook = repo.folder / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\n", "utf-8")
        hook.chmod(0o755)
        repo.commit("Hooks", {".pre-commit-config.yaml": "repos: []\n", ".husky/pre-commit": "npx lint-staged\n",
                              "package.json": '{"lint-staged": {}}\n'})
        self.assertIn("Commit hooks: .husky/pre-commit, .pre-commit-config.yaml, lint-staged in package.json, "
                      "the hook pre-commit in git itself\n", self.corpo("survey", cwd=repo.folder))
        repo.git("config", "core.hooksPath", ".husky")
        self.assertIn("core.hooksPath = .husky", self.corpo("survey", cwd=repo.folder))

    def test_a_fork(self):
        self.repo.commit("First")
        for name in ("origin", "upstream"):
            self.assertNotIn("Several remotes", self.corpo("survey", cwd=self.repo.folder))
            self.repo.git("remote", "add", name, f"https://example.invalid/{name}/x.git")
        self.assertIn("Several remotes", self.corpo("survey", cwd=self.repo.folder))

    def test_it_changes_nothing_and_hides_a_password_in_the_address(self):
        repo = self.repo
        repo.commit("First", {"a.py": "1"})
        repo.git("remote", "add", "origin", "https://user:secret@example.invalid/x.git")
        repo.write(**{"a.py": "2"})
        index, refs = (repo.folder / ".git" / "index").read_bytes(), repo.git("for-each-ref")
        out = self.corpo("survey", cwd=repo.folder)
        self.assertIn("https://example.invalid/x.git", out)
        self.assertNotIn("secret", out)
        self.assertIn("main, 1 uncommitted file", out)
        self.assertEqual((index, refs), ((repo.folder / ".git" / "index").read_bytes(), repo.git("for-each-ref")))

    def test_without_commits_and_outside_git(self):
        self.assertIn("There is no commit yet.", self.corpo("survey", cwd=self.repo.folder))
        self.assertIn("not inside a git repository", self.corpo("survey", cwd=self.tmp, code=2))
        self.corpo("survey", "--months", "0", cwd=self.repo.folder, code=2)

    def test_months_before(self):
        for day, months, wanted in (((2026, 3, 31), 1, (2026, 2, 28)), ((2024, 3, 30), 1, (2024, 2, 29)),
                                    ((2026, 1, 15), 1, (2025, 12, 15)), ((2026, 12, 22), 6, (2026, 6, 22)),
                                    ((2026, 12, 22), 24, (2024, 12, 22))):
            self.assertEqual(survey.months_before(datetime.date(*day), months), datetime.date(*wanted))


if __name__ == "__main__":
    unittest.main()
