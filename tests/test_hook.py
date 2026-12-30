"""The offer to set a project up: when it is made, when it is not, and that nothing it meets disturbs a session."""
import datetime
import json
import os
import subprocess
import unittest

import helper
from corpolib import hook


class Hook(helper.Case):
    def setUp(self):
        super().setUp()
        self.repo = helper.Repo(self.tmp / "p", branch="main")
        self.data = self.tmp / "plugin data"
        self.state = self.data / "offers.json"

    def start(self, cwd=None, source="startup", **env):
        """What the hook answers to a session that starts; None for silence."""
        given = {"session_id": "s", "hook_event_name": "SessionStart", "source": source, "cwd": str(cwd or self.repo.folder)}
        out = self.corpo("hook", "session-start", cwd=self.tmp, given=json.dumps(given),
                         env={"CLAUDE_PLUGIN_DATA": str(self.data), "CLAUDE_CODE_ENTRYPOINT": "cli", **env})
        return json.loads(out) if out else None

    def command(self, *args, cwd=None):
        return self.corpo("hook", *args, cwd=cwd or self.repo.folder)

    def test_the_offer_and_its_shape(self):
        out = self.start()
        self.assertEqual(sorted(out), ["hookSpecificOutput", "systemMessage"])
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SessionStart")
        said = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn('claude --model opus --effort high "/corpo:init"', said)
        self.assertIn('claude --model opus --effort high "/corpo:init"', out["systemMessage"])
        never = next(line.strip() for line in said.splitlines() if "corpo hook never" in line)
        self.assertIn("--data", never)

    def test_once_a_day_for_all_worktrees(self):
        self.repo.commit("First")
        tree = self.repo.worktree("tree", "side")
        self.assertIsNotNone(self.start(self.repo.folder))
        self.assertIsNone(self.start(self.repo.folder))
        self.assertIsNone(self.start(tree.folder))
        self.state.write_text(self.state.read_text("utf-8").replace(datetime.date.today().isoformat(), "2026-01-01"), "utf-8")
        self.assertIsNotNone(self.start(tree.folder))
        other = helper.Repo(self.tmp / "other")
        self.assertIsNotNone(self.start(other.folder))

    def test_never_by_the_command_in_the_offer_and_reset(self):
        said = self.start()["hookSpecificOutput"]["additionalContext"]
        line = next(line.strip() for line in said.splitlines() if "corpo hook never" in line)
        words = subprocess.run(["sh", "-c", "printf '%s\\n' " + line.replace("corpo hook", "", 1)],
                               stdout=subprocess.PIPE).stdout.decode("utf-8").splitlines()     # as Claude's shell reads it
        self.assertEqual(words[0], "never")
        self.assertIn("not offer its setup in this project again", self.command(*words, cwd=self.tmp))
        self.state.write_text(self.state.read_text("utf-8").replace(datetime.date.today().isoformat(), "2026-01-01"), "utf-8")
        self.assertIsNone(self.start())
        self.assertIn('the answer was "never"', self.command("status", "--data", self.data))
        self.command("reset", "--data", self.data)
        self.assertIsNotNone(self.start())

    def test_never_without_a_data_folder_is_honoured_too(self):
        self.command("never")
        self.assertIsNone(self.start())
        self.assertIn('"never"', self.command("status"))
        self.command("reset")
        self.assertIsNotNone(self.start())

    def test_silent_when_nobody_opened_a_terminal(self):
        for source in ("resume", "clear", "compact", "fork"):
            self.assertIsNone(self.start(source=source))
        for entry in ("sdk-cli", "claude-vscode"):
            self.assertIsNone(self.start(CLAUDE_CODE_ENTRYPOINT=entry))
        self.assertFalse(self.state.exists())
        self.assertIsNotNone(self.start(CLAUDE_CODE_ENTRYPOINT="sdk-cli", CORPO_HOOK_TEST="1"))

    def test_silent_outside_a_repository(self):
        self.assertIsNone(self.start(self.tmp))
        for folder in (self.tmp, self.tmp / "not there"):
            said = self.corpo("hook", "never", "--project", folder, cwd=self.tmp, code=2)
            self.assertEqual(said.count("\n"), 1, said)

    def test_silent_when_the_project_is_set_up_anywhere(self):
        self.repo.commit("First")
        bare = self.repo.with_origin()
        for where in ("local branch", "remote branch", "this folder"):
            with self.subTest(where=where):
                self.repo.git("checkout", "--quiet", "-B", "dev", "main")
                helper.set_up(self.repo)
                if where == "remote branch":
                    bare.git("push", "--quiet", "--force", "origin", "dev")
                if where != "this folder":
                    self.repo.git("checkout", "--quiet", "main")
                if where == "remote branch":
                    self.repo.git("branch", "-D", "dev")
                self.assertIsNone(self.start())
        self.assertIn("is set up", self.command("status"))
        self.assertFalse(self.state.exists())

    def test_a_colleagues_setup_or_an_unfinished_own_one(self):
        repo = self.repo.with_origin()
        repo.commit("First")
        repo.git("checkout", "--quiet", "-b", "ab/dev")
        helper.set_up(repo, {"shared_branch": "ab/dev"})
        repo.git("push", "--quiet", "origin", "ab/dev")
        repo.git("checkout", "--quiet", "main")
        self.assertIsNone(self.start())                             # the branch is here: it is mine
        repo.git("branch", "--quiet", "-D", "ab/dev")
        self.assertIsNotNone(self.start())                          # only fetched: a colleague's
        self.command("reset", "--data", self.data)
        repo.git("checkout", "--quiet", "-b", "corpo-setup")
        helper.set_up(repo)
        repo.git("checkout", "--quiet", "main")
        self.assertIsNone(self.start())                             # my setup, not merged yet

    def test_a_damaged_state_or_input_never_disturbs(self):
        self.data.mkdir()
        for text in ("{", "[]", '{"repositories": 5}', '{"repositories": {"x": 1}}', "\udcff".encode("utf-8", "surrogateescape")):
            self.state.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
            self.assertIsNone(self.start())
        self.assertIn("damaged", self.command("status", "--data", self.data))
        self.command("reset", "--data", self.data)
        self.assertIsNotNone(self.start())
        for given in ("", "{", "[]", "null", '{"source": "startup", "cwd": "Z:/not/there"}', '{"source": "startup", "cwd": 5}'):
            self.assertEqual(self.corpo("hook", "session-start", cwd=self.tmp, given=given), "")

    def test_an_offer_that_cannot_be_remembered_is_not_made(self):
        self.data.write_text("a file where the folder should be", "utf-8")
        self.assertIsNone(self.start())

    def test_it_does_not_ask_the_remote(self):
        """`git fetch` is the only thing here that would; the remote is an address that would make it fail loudly."""
        self.repo.commit("First")
        self.repo.git("remote", "add", "origin", str(self.tmp / "nowhere"))
        self.assertIsNotNone(self.start())
        self.assertFalse((self.repo.folder / ".git" / "FETCH_HEAD").exists())

    def test_a_partial_clone_fetches_nothing(self):
        """In a clone without trees git itself asks the remote for what is missing."""
        source = helper.Repo(self.tmp / "source", branch="main")
        source.commit("First", {"a.txt": "a"})
        source.git("checkout", "--quiet", "-b", "dev")
        helper.set_up(source)
        source.git("checkout", "--quiet", "main")
        source.git("config", "uploadpack.allowFilter", "true")
        source.git("clone", "--quiet", "--filter=tree:0", source.folder.as_uri(), str(self.tmp / "part"))
        trace = self.tmp / "trace.txt"
        self.assertIsNotNone(self.start(self.tmp / "part", GIT_TRACE=str(trace)))
        said = trace.read_text("utf-8", "replace")
        self.assertIn("cat-file", said)
        self.assertNotIn("upload-pack", said)

    def test_writing_leaves_no_half_file(self):
        hook.write(str(self.state), {"a": {}})
        self.assertEqual(os.listdir(self.data), ["offers.json"])
        self.assertEqual(hook.read(str(self.state)), {"a": {}})


if __name__ == "__main__":
    unittest.main()
