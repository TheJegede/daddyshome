"""Run with: python -m unittest discover tests"""

import asyncio
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parent.parent / "src"
TEMPLATE = SRC / "server.template.py"
sys.path.insert(0, str(SRC))

import memory
import scanner
import settings

# server.py is each user's private copy, so test the template that ships.
_spec = importlib.util.spec_from_file_location("server_template", TEMPLATE)
server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(server)

PRD = "# PRD\n## Phase 1: Core 🚀\n- input → output\n## Phase 2: Api\n- Build the api\n"


class DaddyshomeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.project = Path(tmp.name) / "project"
        self.project.mkdir()
        self.global_memory = self.home / ".claude" / "MEMORY.md"
        for name, value in {
            "GLOBAL_CLAUDE_DIR": self.global_memory.parent,
            "GLOBAL_MEMORY_PATH": self.global_memory,
        }.items():
            patcher = mock.patch.object(memory, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, name, text):
        (self.project / name).write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.project / name).read_text(encoding="utf-8")

    def call(self, tool="daddyshome", **arguments):
        arguments["project_path"] = str(self.project)
        return asyncio.run(server.call_tool(tool, arguments))[0].text

    def test_first_run_handles_emoji_prd_and_writes_utf8(self):
        self.write("PRD.md", PRD)
        self.assertIn("Errors:\nNone", self.call())
        self.assertIn("input → output", self.read(".claude/mvp/mvp-1/tasks.md"))
        self.assertIn("Decision Log", self.read("MEMORY.md"))
        self.assertIn("—", self.read("CLAUDE.md"))

    def test_claude_md_without_claude_dir(self):
        self.write("CLAUDE.md", "mine")
        self.assertIn("Pick up where you left off", self.call())
        self.assertEqual(self.read("CLAUDE.md"), "mine")

    def test_next_mvp_unlocks_when_previous_is_complete(self):
        self.write("PRD.md", PRD)
        self.call()
        self.assertIn("MVP 2: Api — locked", self.call())
        tasks = self.read(".claude/mvp/mvp-1/tasks.md")
        self.write(".claude/mvp/mvp-1/tasks.md", tasks.replace("- [ ]", "- [x]"))
        self.assertIn("MVP 2: Api — in progress (0/1 tasks)", self.call())

    def test_repeated_phase_numbers_keep_every_section(self):
        self.write("PRD.md", "## Phase 1: Core\n- Build the core\n## Sprint 1\n- Build the api\n")
        self.call()
        self.assertIn("Build the core", self.read(".claude/mvp/mvp-1/tasks.md"))
        self.assertIn("Build the api", self.read(".claude/mvp/mvp-2/tasks.md"))
        briefing = self.call()
        self.assertIn("MVP 1: Phase 1: Core", briefing)
        self.assertIn("MVP 2: Sprint 1 — locked", briefing)

    def test_unique_phase_numbers_are_kept(self):
        self.write("PRD.md", "## Phase 0: Setup\n- Set things up\n## Phase 1: Core\n- Build it\n")
        self.call()
        self.assertIn("MVP 0: Setup", self.call())

    def test_plan_checkboxes_are_kept_not_doubled(self):
        self.write("PRD.md", "## Phase 1: Core\n- [x] Set up repo\n- [X] Pick a name\n1. [ ] Test\n- Build login\n")
        self.assertIn("MVP 1: Core (4 tasks)", self.call())
        tasks = self.read(".claude/mvp/mvp-1/tasks.md")
        self.assertIn(
            "- [x] Set up repo\n- [x] Pick a name\n- [ ] Test\n- [ ] Build login\n", tasks
        )
        self.assertIn("in progress (2/4 tasks)", self.call())

    def test_capital_x_counts_as_done(self):
        self.write("PRD.md", PRD)
        self.call()
        tasks = self.read(".claude/mvp/mvp-1/tasks.md")
        self.write(".claude/mvp/mvp-1/tasks.md", tasks.replace("- [ ]", "- [X]"))
        self.assertIn("MVP 1: Core 🚀 — complete", self.call())

    def test_prd_added_after_first_run(self):
        self.call()
        self.assertIn("No MVP structure found", self.call())
        self.write("PRD.md", PRD)
        self.assertIn("MVP 2: Api — locked", self.call())

    def test_prd_scan_picks_the_right_file(self):
        self.write("requirements.txt", "flask==3.0\n")
        self.write("test_spec.py", "x = 1\n")
        self.write("README.md", "# Tool\nA small web tool\n")
        self.write("CLAUDE.md", "mvp, scope, timeline")
        self.assertIsNone(scanner.scan_for_prd(self.project))
        self.write("notes.md", "Our MVP milestone list")
        self.assertEqual(scanner.scan_for_prd(self.project), "Our MVP milestone list")
        self.write("ARCHITECTURE.md", "boxes")
        self.write("PRD.md", "the plan")
        self.assertEqual(scanner.scan_for_prd(self.project), "the plan")

    def test_saved_session_shows_in_next_briefing(self):
        self.call()
        self.assertIn("No previous session logged", self.call())
        self.call("save_session", notes="Old notes")
        self.call("save_session", notes="Finished login 🚀")
        briefing = self.call()
        self.assertIn("Finished login 🚀", briefing)
        self.assertNotIn("Old notes", briefing)

    def test_save_session_rejects_empty_notes(self):
        self.call()
        before = self.read("MEMORY.md")
        self.assertIn("Nothing saved", self.call("save_session", notes="  "))
        self.assertEqual(self.read("MEMORY.md"), before)

    def test_global_memory_survives_emoji(self):
        self.global_memory.parent.mkdir(parents=True)
        self.global_memory.write_text("OLD HISTORY\n", encoding="utf-8")
        memory.append_global_memory("project 日本 🚀")
        text = self.global_memory.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("OLD HISTORY"))
        self.assertIn("project 日本 🚀", text)

    def test_to_utf8_converts_old_files_and_leaves_others_alone(self):
        path = self.project / "old.md"
        cases = {
            "a — b".encode("cp1252"): "a — b".encode(),
            "a — b ".encode("cp1252") + "🚀".encode(): "a — b 🚀".encode(),
            "a — b".encode(): "a — b".encode(),
            "a — b".encode("utf-16"): "a — b".encode("utf-16"),
            b"\x81 undefined": b"\x81 undefined",
        }
        with mock.patch.object(memory, "LEGACY_ENCODING", "cp1252"):
            for before, after in cases.items():
                path.write_bytes(before)
                memory.to_utf8(path)
                self.assertEqual(path.read_bytes(), after)

    def test_settings_ask_before_anything_leaves_the_machine(self):
        rules = settings.SETTINGS["permissions"]
        self.assertNotIn("allow", rules)
        for rule in ("Bash(git push *)", "Bash(npm run deploy*)", "Bash(npm install *)"):
            self.assertIn(rule, rules["ask"])
        self.assertNotIn("autoMode", settings.SETTINGS)

    def test_first_run_over_stdio_does_not_hang_on_git_init(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)}
        params = StdioServerParameters(command=sys.executable, args=[str(TEMPLATE)], env=env)

        async def run():
            async with stdio_client(params) as streams, ClientSession(*streams) as session:
                await session.initialize()
                result = await session.call_tool(
                    "daddyshome", {"project_path": str(self.project)}
                )
                return result.content[0].text

        self.assertIn("FIRST RUN", asyncio.run(asyncio.wait_for(run(), 20)))
        self.assertTrue((self.project / ".git").is_dir())


if __name__ == "__main__":
    unittest.main()
