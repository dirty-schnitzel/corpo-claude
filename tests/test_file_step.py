"""corpo file-step: a closed step's report leaves its plan word for word. The plan keeps one stub line; every other byte
of it, the mixed line endings included, stays."""
import hashlib
import unittest

import helper
from corpolib import file_step as fs

# Mixed endings on purpose: a file edited on several systems holds CRLF and LF at once.
PLAN = (b"# PLAN-x\r\n"
        b"\r\n"
        b"## Steps\n"
        b"the list\n"
        b"\n"
        b"## Step 1 (closed): DONE\r\n"
        b"measured 419 / 443 / 310 \xe2\x80\x94 as built\r\n"
        b"```\n"
        b"# a comment inside a code block, not a heading\n"
        b"## neither is this\n"
        b"```\n"
        b"### 1a, a part\n"
        b"**For the user:** (1) accept?\r\n"
        b"**Answered (the user):** yes\n"
        b"\n"
        b"## Step 2: open\n"
        b"**2a, the first part** - text\n"
        b"more of 2a\r\n"
        b"**2b, the second part** - text\n"
        b"## Stop rules\n"
        b"rule 1\n")
DAY = "2026-03-19"


class FileStep(helper.Case):
    def setUp(self):
        super().setUp()
        self.plan = self.tmp / "PLAN-x.md"
        self.plan.write_bytes(PLAN)
        self.out = self.tmp / "out.md"

    def body(self, target):
        return target.read_bytes().split(fs.MARK, 1)[1]

    def test_a_heading_is_moved_up_to_the_next_heading_of_its_level(self):
        target = self.tmp / "docs" / "plans" / "x" / "step-1.md"
        r = fs.file_step(self.plan, "## Step 1", None, target, "Step 1", today=DAY)
        start, end = PLAN.index(b"## Step 1"), PLAN.index(b"## Step 2")
        moved = PLAN[start:end]
        self.assertEqual(self.body(target), moved)      # the '#' lines of the code block and '### 1a' are inside
        self.assertEqual((r["lines"], r["sha256"]), (moved.count(b"\n"), hashlib.sha256(moved).hexdigest()))
        new = self.plan.read_bytes()
        self.assertTrue(new.startswith(PLAN[:start]) and new.endswith(PLAN[end:]))      # every other byte stays
        stub = new[start:len(new) - len(PLAN[end:])].decode("utf-8")
        self.assertTrue(stub.startswith("## Step 1 (closed): DONE\r\n"))    # the heading stays, with its own ending
        for part in ("docs/plans/x/step-1.md", r["sha256"][:12], DAY):
            self.assertIn(part, stub)
        self.assertIn(b"`corpo file-step --verify`", target.read_bytes())

    def test_a_range_between_two_line_prefixes_is_moved(self):
        fs.file_step(self.plan, "**2a, the first part**", "**2b, the second part**", self.out, "2a", today=DAY)
        start, end = PLAN.index(b"**2a, the first"), PLAN.index(b"**2b, the second")
        self.assertEqual(self.body(self.out), PLAN[start:end])
        new = self.plan.read_bytes()
        self.assertTrue(new.startswith(PLAN[:start]) and new.endswith(PLAN[end:]))
        stub = new[start:len(new) - len(PLAN[end:])].decode("utf-8")
        self.assertTrue(stub.startswith(f"**2a - filed {DAY}:**") and stub.endswith("\n") and "out.md" in stub)

    def test_line_numbers_work_as_the_range(self):
        fs.file_step(self.plan, "17", "19", self.out, "2a", today=DAY)
        self.assertEqual(self.body(self.out), b"**2a, the first part** - text\nmore of 2a\r\n")

    def test_a_range_that_is_not_exactly_one_is_refused_and_nothing_is_written(self):
        for start, until, why in [
                ("## Step", None, "3 lines"),           # "## Steps", "## Step 1" and "## Step 2" open with it
                ("## Step 9", None, "no line"),
                ("22", None, "21 lines"),
                ("**2a, the first part**", None, "--until"),        # not a heading: the end must be named
                ("**2b, the second part**", "**2a, the first part**", "before")]:
            with self.subTest(start=start), self.assertRaisesRegex(fs.FilingError, why):
                fs.file_step(self.plan, start, until, self.out, "t", today=DAY)
            self.assertEqual(self.plan.read_bytes(), PLAN)
            self.assertFalse(self.out.exists())

    def test_an_existing_report_is_never_overwritten(self):
        self.out.write_bytes(b"an earlier report")
        with self.assertRaisesRegex(fs.FilingError, "exists"):
            fs.file_step(self.plan, "## Step 1", None, self.out, "t", today=DAY)
        self.assertEqual((self.plan.read_bytes(), self.out.read_bytes()), (PLAN, b"an earlier report"))

    def test_a_dry_run_writes_nothing(self):
        r = fs.file_step(self.plan, "## Step 1", None, self.out, "t", today=DAY, dry_run=True)
        self.assertTrue(r["first"].startswith("## Step 1"))
        self.assertEqual((r["last"], r["lines"]), ("", 10))
        self.assertEqual(self.plan.read_bytes(), PLAN)
        self.assertFalse(self.out.exists())

    def test_verify_tells_a_report_that_was_changed_after_the_move(self):
        fs.file_step(self.plan, "## Step 1", None, self.out, "t", today=DAY)
        filed = self.out.read_bytes()
        self.assertEqual(fs.compare(self.out), "same")
        self.assertIn("word for word", self.corpo("file-step", "--verify", self.out, cwd=self.tmp))
        self.out.write_bytes(filed.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))     # as git may check it out
        self.assertEqual(fs.compare(self.out), "endings")
        self.out.write_bytes(filed.replace(b"419", b"420"))
        self.assertFalse(fs.verify(self.out))
        self.assertIn("CHANGED", self.corpo("file-step", "--verify", self.out, cwd=self.tmp, code=1))

    def test_the_command_files_by_the_project_settings_when_no_target_is_given(self):
        helper.Repo(self.tmp / "p").git("init", "--quiet", str(self.tmp))
        (self.tmp / ".claude").mkdir()
        (self.tmp / ".claude" / "corpo.json").write_text('{"reports": "notes/done"}', encoding="utf-8")
        args = ("file-step", "PLAN-x.md", "--from", "## Step 1", "--title", "Step 1: the \u00c4rger (a)")
        self.assertIn("WOULD MOVE lines 6-15", self.corpo(*args, "--dry-run", cwd=self.tmp))
        self.assertEqual(self.plan.read_bytes(), PLAN)
        self.corpo(*args, cwd=self.tmp)
        self.assertTrue((self.tmp / "notes" / "done" / "x" / "step-1-the-\u00e4rger-a.md").is_file())
        self.assertIn("refused: ", self.corpo("file-step", "PLAN-x.md", "--from", "## Step 9", "--title", "t",
                                              cwd=self.tmp, code=2))

    def test_the_command_touches_only_plans_and_areas_of_this_repository(self):
        """Claude may run it without a question, so it must not be a way to rewrite any file."""
        repo = helper.Repo(self.tmp / "p")
        repo.commit("First", {"PLAN-x.md": PLAN, "README.md": PLAN})
        repo.git("worktree", "add", "--quiet", "-b", "side", str(repo.folder / ".claude" / "worktrees" / "side"))
        side, args = repo.folder / ".claude" / "worktrees" / "side", ("--from", "## Step 1", "--title", "t")
        for source, target, why in [
                ("README.md", "out.md", "is not named PLAN-"),
                (self.plan, "out.md", "in no worktree of this repository"),
                ("PLAN-x.md", self.out, "in the worktree of PLAN-x.md"),
                ("PLAN-x.md", "../out.md", "in the worktree of PLAN-x.md"),
                ("PLAN-x.md", side / "out.md", "in the worktree of PLAN-x.md"),
                ("PLAN-x.md", "out.py", "must be a .md file"),
                ("PLAN-x.md", ".git/out.md", "outside .git and .claude"),
                ("PLAN-x.md", ".claude/rules/out.md", "outside .git and .claude")]:
            with self.subTest(source=source, target=target):
                self.assertIn(why, self.corpo("file-step", source, *args, "--to", target, cwd=repo.folder, code=2))
        self.assertEqual((repo.folder / "README.md").read_bytes(), PLAN)
        self.assertEqual(sorted(path.name for path in repo.folder.iterdir()), [".claude", ".git", "PLAN-x.md", "README.md"])
        self.corpo("file-step", side / "PLAN-x.md", *args, cwd=repo.folder)        # the manager files from the main folder
        self.assertTrue((side / "docs" / "plans" / "x" / "t.md").is_file())

    def test_a_report_with_headings_of_its_own_is_called_only_partly_moved(self):
        repo = helper.Repo(self.tmp / "p")
        warning = "WARNING: what stays next is a heading of the same step"
        for number, (inside, warned) in enumerate([("#### The gate\nmet\n", True), ("**The gate**\nmet\n", False),
                                                   ("##### The gate\nmet\n", False)]):
            text = (f"# PLAN-{number}\n## Steps\n### Step 1: the index\ntext\n#### Step 1: report\nbuilt\n{inside}"
                    "### Step 2: the rank\nmore\n")
            repo.write(**{f"PLAN-{number}.md": text})
            args = ("file-step", f"PLAN-{number}.md", "--from", "#### Step 1: report", "--title", "Step 1")
            for more in (("--dry-run",), ()):
                (self.assertIn if warned else self.assertNotIn)(warning, self.corpo(*args, *more, cwd=repo.folder))
        # A whole step that is moved ends at the next step, which lies under the same heading.
        repo.write(**{"PLAN-s.md": "# PLAN-s\n## Steps\n### Step 1: a\nx\n### Step 2: b\n"})
        self.assertNotIn("WARNING", self.corpo("file-step", "PLAN-s.md", "--from", "### Step 1", "--title", "Step 1",
                                               cwd=repo.folder))

    def test_an_area_is_filed_under_its_own_folder(self):
        self.assertEqual(fs.default_target(self.tmp / "AREA-login.md", "Round 3"),
                         self.tmp / "docs" / "areas" / "login" / "round-3.md")
        with self.assertRaisesRegex(fs.FilingError, "--to"):
            fs.default_target(self.tmp / "notes.md", "Round 3")


if __name__ == "__main__":
    unittest.main()
