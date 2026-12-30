"""The documentation against the plugin: links, commands, codes, settings, and the filled-in example."""
import json
import re
import unittest
from urllib.parse import unquote

import helper
from corpolib import check, config, file_step

DOCS = helper.PLUGIN / "docs"
EXAMPLE = DOCS / "example"
SKILLS = {path.parent.name for path in (helper.PLUGIN / "skills").glob("*/SKILL.md")}
PAGES = {path: path.read_text(encoding="utf-8")
         for path in [helper.ROOT / "README.md", helper.ROOT / "CHANGELOG.md", *sorted(helper.PLUGIN.rglob("*.md"))]}


def anchors(text):
    """The names GitHub gives to the headings of a page."""
    return {re.sub(r"[^\w\- ]", "", title.lower()).strip().replace(" ", "-")
            for title in re.findall(r"(?m)^#+ (.+)$", text)}


class Docs(unittest.TestCase):
    def test_every_link_leads_somewhere(self):
        seen = 0
        for path, text in PAGES.items():
            for link in re.findall(r"\]\(([^)\s]+)\)", text):
                if re.match(r"[a-z]+:", link):
                    continue
                name, _, anchor = unquote(link).partition("#")
                target = (path.parent / name).resolve() if name else path
                self.assertTrue(target.exists(), f"{path.name} links to {link}")
                if anchor:
                    self.assertIn(anchor, anchors(target.read_text(encoding="utf-8")), f"{path.name}: {link}")
                seen += 1
        self.assertGreater(seen, 10)

    def test_every_command_exists_and_the_readme_has_them_all(self):
        for path, text in PAGES.items():
            for name in re.findall(r"/corpo:([a-z-]+)", text):
                self.assertIn(name, SKILLS, path.name)
        for page in (helper.ROOT / "README.md", DOCS / "roles.md"):
            self.assertEqual(set(re.findall(r"/corpo:([a-z-]+)", PAGES[page])), SKILLS, page.name)

    def test_every_code_of_the_check_is_explained(self):
        source = (helper.TOOLS / "corpolib" / "check.py").read_text(encoding="utf-8")
        used = set(re.findall(r'Fault\("([a-z-]+)"', source))
        self.assertEqual(used, set(re.findall(r"(?m)^  ([a-z]+(?:-[a-z]+)+)\s", check.__doc__)))
        self.assertEqual(used, set(re.findall(r"(?m)^\| `([a-z-]+)`", PAGES[DOCS / "troubleshooting.md"])))

    def test_every_setting_is_explained_with_its_default(self):
        table = PAGES[DOCS / "files.md"].split("## `.claude/corpo.json`")[1].split("\n## ")[0]
        rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in table.split("\n")
                if line.startswith("| `")]
        told = {}
        for names, default, _ in rows:
            told.update(zip(re.findall(r"`([^`]+)`", names), re.findall(r"`([^`]+)`", default)))
        for key, default, _ in config.rows(config.DEFAULTS, {}):
            key = re.sub(r"^roles\.\w+\.", "roles.<role>.", key)
            if key.endswith(".effort"):
                self.assertIn(default, ('"high"', '"xhigh"'))
                continue
            self.assertEqual(json.loads(told[key]), json.loads(default), key)
        self.assertIn('planner `"xhigh"`', table)


class Example(helper.Case):
    def test_the_filed_step_is_the_one_that_was_moved(self):
        reports = sorted((EXAMPLE / "plans").rglob("*.md"))
        self.assertTrue(reports)
        for path in reports:
            self.assertNotEqual(file_step.compare(path), "changed", path.name)
            data = file_step.plain(path.read_bytes())
            sha = re.search(rb"with plain line feeds: (\w+)", data).group(1).decode()
            self.assertIn(f"docs/plans/{path.parent.name}/{path.name}` (", PAGES[EXAMPLE / "PLAN-dashboard.md"])
            self.assertIn(sha[:12], PAGES[EXAMPLE / "PLAN-dashboard.md"])

    def test_as_a_project_it_has_no_fault(self):
        """The files in the places that the example's README names: what a user would see from `corpo check`."""
        repo = helper.Repo(self.tmp / "project")
        logs = {f"docs/{path.relative_to(EXAMPLE).as_posix()}": PAGES[path]
                for path in EXAMPLE.rglob("*.md") if path.parent != EXAMPLE}
        helper.set_up(repo, **{name: PAGES[EXAMPLE / name] for name in ("HANDOFF.md", "AREA-combat-movement.md")},
                      **{name: text for name, text in logs.items() if "/areas/" in name},
                      **{"combat/decision_log.py": "a\n"})
        plan = repo.worktree("dashboard", "dashboard")
        plan.commit("The plan", {"PLAN-dashboard.md": PAGES[EXAMPLE / "PLAN-dashboard.md"], "combat/decision_log.py": "b\n",
                                 **{name: text for name, text in logs.items() if "/plans/" in name}})
        self.assertEqual(self.corpo("check", "--no-fetch", cwd=repo.folder), "no faults found\n")
        out = self.corpo("gather", "--no-fetch", cwd=repo.folder)
        self.assertIn("PLAN-dashboard.md and AREA-combat-movement.md (one of the two blocks already names the other)", out)


if __name__ == "__main__":
    unittest.main()
