"""The small parts: globs, the reading of a status block, git's binary folder listing."""
import unittest

import helper
from corpolib import blocks, globs
from corpolib.project import path_of, plan_files


class Globs(unittest.TestCase):
    def test_what_a_pattern_covers(self):
        for pattern, path, covered in [
                ("src/api", "src/api/a/b.py", True), ("src/api/", "src/api/a.py", True), ("src/api", "src/apis/a.py", False),
                ("src/api/a.py", "src/api/a.py", True), ("./src", "src/a", True), ("src\\api", "src/api/a.py", True),
                ("src/*.py", "src/a.py", True), ("src/*.py", "src/b/a.py", False), ("src/*", "src/b/a.py", True),
                ("src/**/*.py", "src/a.py", True), ("src/**/*.py", "src/b/c/a.py", True), ("src/**", "src/b/c", True),
                ("**/test_*.py", "test_a.py", True), ("**/test_*.py", "x/y/test_a.py", True),
                ("*.md", "docs/a.md", False), ("a?.txt", "ab.txt", True), ("a[0-9].txt", "a7.txt", True),
                ("a[!0-9].txt", "a7.txt", False), ("a[z-b].txt", "x", False), ("a+b (c).txt", "a+b (c).txt", True),
                (".", "anything/at/all", True), ("**", "anything/at/all", True)]:
            with self.subTest(pattern=pattern, path=path):
                self.assertEqual(globs.matching([pattern], [path]), [path] if covered else [])

    def test_patterns_meet_before_the_files_exist(self):
        self.assertEqual(globs.shared_patterns(["src/api"], ["src/api/new.py", "docs"]), ["src/api/new.py"])
        self.assertEqual(globs.shared_patterns(["src/api/new.py"], ["src"]), ["src/api/new.py"])
        self.assertEqual(globs.shared_patterns(["src/a"], ["src/b"]), [])


class Blocks(unittest.TestCase):
    def test_a_good_block(self):
        block = blocks.find(helper.plan("search - fast", "search", Code="`src/a`, `b/*.py`", Running="an executor in `w/s`"),
                            "PLAN-search.md")
        self.assertEqual((block.topic, block.state, block.home, block.faults), ("search - fast", "APPROVED", "search", []))
        self.assertEqual(str(block.updated), "2026-03-02 10:00:00")
        self.assertEqual((block.paths(), block.runs()), (["src/a", "b/*.py"], True))
        good = blocks.find(helper.area("login", Owns="`src/login`"), "AREA-login.md")
        self.assertEqual((good.is_area, good.state, good.paths(), good.faults), (True, "ACTIVE", ["src/login"], []))
        done = blocks.find(helper.plan("x", "x", state="DONE 2026-03-05 (approved 2026-03-01)"), "PLAN-x.md")
        self.assertTrue(done.finished and not done.faults)

    def test_a_block_in_a_code_example_is_not_the_block(self):
        self.assertIsNone(blocks.find("# How to\n```\n" + helper.plan("x", "x") + "\n```\n", "PLAN-x.md"))

    def test_the_faults_are_named(self):
        for text, said in [
                (helper.plan("x", "x", leave_out=("Needs",)), '"Needs" is missing'),
                (helper.plan("x", "x", Needs=""), '"Needs" is empty'),
                (helper.plan("x", "x", state="RUNNING"), "no known state"),
                (helper.plan("x", "x", state="APPROVED"), "without the date"),
                (helper.plan("x", "x", Home="the branch x"), "in backticks"),
                (helper.plan("x", "x", Updated="yesterday"), "no date and time"),
                (helper.plan("x", "x").replace("<!-- /status -->", ""), "closing line")]:
            with self.subTest(said=said):
                faults = blocks.find(text, "PLAN-x.md").faults
                self.assertEqual(len(faults), 1, faults)
                self.assertIn(said, faults[0])

    def test_a_finished_plan_without_a_block_is_recognised(self):
        self.assertTrue(blocks.looks_finished("# PLAN-old: DONE 2026-01-05\n"))
        self.assertTrue(blocks.looks_finished("# PLAN-old\n\n**Status:** DONE\n"))
        self.assertFalse(blocks.looks_finished("# PLAN-new\n\nStep 1 is not done.\n"))


class GitForms(unittest.TestCase):
    def test_the_files_at_the_top_of_a_branch(self):
        for size in (20, 32):
            tree = (b"100644 PLAN-a.md\0" + b"\x00 1\n" * (size // 4) + b"40000 PLAN-b.md\0" + b"x" * size
                    + b"100755 AREA-c.md\0" + b"\x00" * size + b"100644 notes.md\0" + b"y" * size)
            self.assertEqual(plan_files(tree), ["PLAN-a.md", "AREA-c.md"])
        self.assertEqual(plan_files(None), [])

    def test_the_path_in_a_status_line(self):
        self.assertEqual(path_of(" M src/a.py"), "src/a.py")
        self.assertEqual(path_of("R  old.py -> new.py"), "new.py")
        self.assertEqual(path_of('?? "a b.txt"'), "a b.txt")


if __name__ == "__main__":
    unittest.main()
