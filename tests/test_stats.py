"""corpo stats: right sums from made-up transcripts, and nothing private in the output."""
import json
import os
import re
import unittest

import helper


class Stats(helper.Case):
    def setUp(self):
        super().setUp()
        self.repo = helper.Repo(self.tmp / "p")
        self.repo.commit("First")
        self.tree = self.repo.worktree("tree", "side")

    def transcript(self, name, cwd, day, prompt, sizes, folder=None, extra=()):
        """A session of len(sizes) requests; its records' keys are in no fixed order."""
        project = re.sub(r"[^A-Za-z0-9]", "-", str(folder or cwd))
        path = self.claude / "projects" / project / (name + ".jsonl")
        path.parent.mkdir(parents=True, exist_ok=True)
        records = [{"type": "mode", "mode": "normal"},
                   {"cwd": str(cwd), "timestamp": day + "T10:00:00Z", "type": "user", "parentUuid": None,
                    "message": {"role": "user", "content": prompt}}]
        for n, size in enumerate(sizes):
            usage = {"input_tokens": 1000, "cache_read_input_tokens": size - 1000, "cache_creation_input_tokens": None}
            for part in ({"type": "text", "text": "SECRET ANSWER"},
                         {"type": "tool_use", "name": "Bash", "input": {"command": "python -c 'print(1)'" if n else "ls"}}):
                records.append({"message": {"id": f"{name}-{n}", "usage": usage, "content": [part], "model": "m"},
                                "parentUuid": "u", "type": "assistant", "cwd": str(cwd)})
        lines = [json.dumps(r) for r in [*records, *extra]] + ['{"type": "assistant", "message": {"cut off']
        path.write_text("\n".join(lines), encoding="utf-8")

    def test_the_sums(self):
        self.transcript("one", self.repo.folder, "2026-03-01", "Read the handoff and go on: SECRET QUESTION", [50000, 250000],
                        extra=[{"type": "system", "subtype": "compact_boundary"},
                               {"type": "assistant", "isSidechain": True, "message": {"usage": {"input_tokens": 999999}}}])
        self.transcript("two", self.tree.folder, "2026-03-05",
                        "<command-message>x</command-message><command-name>/corpo:executor</command-name>", [100000])
        gone = self.repo.folder / ".claude" / "worktrees" / "gone"
        self.transcript("three", gone, "2026-03-09", [{"type": "text", "text": "Do it"}], [100000])
        self.transcript("other", str(self.repo.folder) + "-two", "2026-03-09", "another project", [100000])
        said = self.corpo("stats", cwd=self.tree.folder)
        for line in ("sessions: 3 (2026-03-01 .. 2026-03-09)", "requests (steps): 4",
                     "average 125k tokens, median 100k", "requests above 200k: 25 %; tokens that are the part above 200k: 10 %",
                     "the largest 1 of the sessions (a sixth) hold 60 % of all tokens",
                     "sessions that opened by asking for the handoff: 1 of 3", "opened with a corpo skill: executor 1",
                     "compactions: 1;", "shell calls: 4, of them inline scripts (python -c and the like): 25 %"):
            self.assertIn(line, said)
        for private in ("SECRET", str(self.tmp), os.path.basename(self.tmp), "tree"):
            self.assertNotIn(private, said)
        self.assertIn("sessions: 2 ", self.corpo("stats", "--since", "2026-03-05", cwd=self.repo.folder))
        self.assertIn("sessions: 1 ", self.corpo("stats", "--until", "2026-03-05", cwd=self.repo.folder))
        self.assertIn("not a day", self.corpo("stats", "--since", "May", cwd=self.repo.folder, code=2))

    def test_no_sessions(self):
        self.assertIn("no sessions", self.corpo("stats", cwd=self.repo.folder))


if __name__ == "__main__":
    unittest.main()
