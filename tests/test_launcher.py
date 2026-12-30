"""bin/corpo and bin/corpo.cmd: they find a Python that works, pass everything through, and say plainly when there is
none. Also the hook's one command line, in each shell that Claude Code may start it with."""
import json
import os
import shlex
import shutil
import subprocess
import sys
import unittest

import helper

BIN = helper.PLUGIN / "bin"
WINDOWS = os.name == "nt"
SH = shutil.which("sh")
# A stand-in for tools/corpo.py that shows what reached it.
SHOW = ("import sys\n"
        "sys.stdout.write(repr(sys.argv[1:]) + sys.stdin.read())\n"
        "sys.exit(7)\n")


class Launcher(helper.Case):
    def setUp(self):
        super().setUp()
        self.plugin = self.tmp / "the plugin"
        shutil.copytree(helper.PLUGIN, self.plugin, ignore=shutil.ignore_patterns("__pycache__"))
        (self.plugin / "tools" / "corpo.py").write_text(SHOW, "utf-8")
        self.fake = self.tmp / "fake"
        self.fake.mkdir()

    def path_with(self, *names):
        """A PATH where the given Python commands exist only as placeholders that print a message and fail."""
        for name in names:
            script = self.fake / name
            script.write_bytes(b"#!/bin/sh\necho 'Python was not found'\nexit 49\n")
            script.chmod(0o755)
            (self.fake / (name + ".cmd")).write_bytes(b"@echo Python was not found\r\n@exit /b 49\r\n")
        return os.pathsep.join([str(self.fake), os.environ["PATH"]])

    def run_it(self, command, given="", **env):
        done = subprocess.run(command, cwd=str(self.tmp), env=dict(self.env, **env), input=given.encode("utf-8"),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")

    @unittest.skipUnless(SH, "needs sh")
    def test_sh(self):
        words = ["file-step", "two words", 'a "quote"', "it's", "", "$HOME *"]
        line = " ".join(map(shlex.quote, ["../the plugin/bin/corpo", *words]))
        (self.fake / "call.sh").write_bytes((line + "\n").encode("utf-8"))
        for shell in filter(None, (SH, shutil.which("dash"))):
            code, out, _ = self.run_it([shell, "-c", "cd fake && . ./call.sh"], "the input")
            self.assertEqual((code, out), (7, repr(words) + "the input"))
        code, out, _ = self.run_it([SH, str(self.plugin / "bin" / "corpo"), "x"])       # a path as the system writes it
        self.assertEqual((code, out), (7, "['x']"))

    @unittest.skipUnless(SH and WINDOWS, "only Git Bash rewrites paths")
    def test_sh_where_git_bash_must_not_rewrite_paths(self):
        code, out, err = self.run_it([SH, "-c", '"$(cygpath -u "$0")" x', str(self.plugin / "bin" / "corpo")],
                                     MSYS_NO_PATHCONV="1")
        self.assertEqual((code, out), (7, "['x']"), err)

    @unittest.skipUnless(SH, "needs sh")
    def test_sh_steps_over_a_placeholder(self):
        first = "python" if WINDOWS else "python3"
        other = shutil.which("py") if WINDOWS else shutil.which("python")
        if not other:
            self.skipTest("only one Python command here")
        code, out, _ = self.run_it([SH, str(self.plugin / "bin" / "corpo"), "x"], PATH=self.path_with(first))
        self.assertEqual((code, out), (7, "['x']"))

    @unittest.skipUnless(SH, "needs sh")
    def test_sh_without_any_python(self):
        path = self.path_with("python", "python3", "py")
        code, out, err = self.run_it([SH, str(self.plugin / "bin" / "corpo"), "x"], PATH=path)
        self.assertEqual((code, out), (3, ""))
        self.assertIn("corpo needs Python 3.9 or newer", err)
        self.assertEqual(err.count("\n"), 1)

    @unittest.skipUnless(SH, "needs sh")
    def test_sh_through_a_symbolic_link(self):
        links = self.tmp / "links"
        links.mkdir()
        try:
            os.symlink(os.path.join("..", "the plugin", "bin", "corpo"), links / "first")
            os.symlink("first", links / "corpo")
        except OSError:
            self.skipTest("this account may not make symbolic links")
        code, out, _ = self.run_it([SH, str(links / "corpo"), "x"])
        self.assertEqual((code, out), (7, "['x']"))

    @unittest.skipUnless(WINDOWS, "Windows only")
    def test_cmd(self):
        script = str(self.plugin / "bin" / "corpo.cmd")
        code, out, err = self.run_it(f'cmd /d /c ""{script}" file-step "two words" "## Step 1 (a, b)" 50!"', "the input")
        self.assertEqual((code, out), (7, repr(["file-step", "two words", "## Step 1 (a, b)", "50!"]) + "the input"), err)
        code, out, _ = self.run_it([script, "x"], PATH=self.path_with("python"))
        self.assertEqual((code, out), (7, "['x']"))
        code, out, err = self.run_it([script, "x"], PATH=self.path_with("python", "python3", "py"))
        self.assertEqual((code, out), (3, ""))
        self.assertIn("corpo needs Python 3.9 or newer", err)

    def test_the_hooks_command_line_in_every_shell(self):
        settings = json.loads((helper.PLUGIN / "hooks" / "hooks.json").read_text("utf-8"))
        entry = settings["hooks"]["SessionStart"][0]
        self.assertEqual(entry["matcher"], "startup")
        line = entry["hooks"][0]["command"]
        shells = [[shell, "-c", line] for shell in (SH, shutil.which("dash")) if shell]
        if WINDOWS:                 # Claude Code rewrites the placeholder like this for PowerShell
            shells += [[shell, "-NoProfile", "-Command", line.replace("${CLAUDE", "${env:CLAUDE")]
                       for shell in ("powershell", "pwsh") if shutil.which(shell)]
        self.assertTrue(shells)
        for command in shells:
            with self.subTest(shell=command[0]):
                code, out, err = self.run_it(command, "the input", CLAUDE_PLUGIN_ROOT=str(self.plugin))
                self.assertEqual((code, out.strip(), err), (0, "['hook', 'session-start']the input", ""))
                code, out, err = self.run_it(command, CLAUDE_PLUGIN_ROOT=str(self.plugin),
                                             PATH=self.path_with("python", "python3", "py"))
                self.assertEqual((code, out.strip(), err), (0, "", ""))
                for name in os.listdir(self.fake):
                    (self.fake / name).unlink()

    def test_line_endings_and_the_executable_bit(self):
        self.assertNotIn(b"\r", (BIN / "corpo").read_bytes())
        for script in (BIN / "corpo.cmd", helper.PLUGIN / "hooks" / "session-start.cmd"):
            data = script.read_bytes()
            self.assertEqual(data.count(b"\n"), data.count(b"\r\n"), script.name)
        if (helper.ROOT / ".git").exists():
            listed = subprocess.run(["git", "ls-files", "-s", "plugins/corpo/bin/corpo"], cwd=str(helper.ROOT),
                                    stdout=subprocess.PIPE).stdout
            self.assertTrue(listed.startswith(b"100755"), listed)

    def test_nothing_newer_than_python_3_9(self):
        import ast
        for path in [*helper.TOOLS.rglob("*.py"), *(helper.ROOT / "tests").glob("*.py")]:
            ast.parse(path.read_text("utf-8"), str(path), feature_version=(3, 9))
        self.assertGreaterEqual(sys.version_info, (3, 9))


if __name__ == "__main__":
    unittest.main()
