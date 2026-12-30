"""Run with: python -m unittest discover tests"""

import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

from daddyshome import install, memory, profile, scanner, server, settings

PRD = "# PRD\n## Phase 1: Core 🚀\n- input → output\n## Phase 2: Api\n- Build the api\n"


class DaddyshomeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.project = Path(tmp.name) / "project"
        self.project.mkdir()
        self.global_memory = self.home / ".claude" / "MEMORY.md"
        self.profile = self.home / ".claude" / "daddyshome" / "profile.md"
        self.skill = self.home / ".claude" / "skills" / "daddyshome"
        for module, name, value in (
            (memory, "GLOBAL_CLAUDE_DIR", self.global_memory.parent),
            (memory, "GLOBAL_MEMORY_PATH", self.global_memory),
            (profile, "PROFILE_PATH", self.profile),
            (install, "SKILL_PATH", self.skill),
        ):
            patcher = mock.patch.object(module, name, value)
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
        self.assertIn("—", self.read("ERRORS.md"))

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
        env["PYTHONPATH"] = str(SRC)
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "daddyshome"], env=env
        )

        async def run():
            async with stdio_client(params) as streams, ClientSession(*streams) as session:
                await session.initialize()
                result = await session.call_tool(
                    "daddyshome", {"project_path": str(self.project)}
                )
                return result.content[0].text

        self.assertIn("FIRST RUN", asyncio.run(asyncio.wait_for(run(), 20)))
        self.assertTrue((self.project / ".git").is_dir())

    def test_profile_goes_into_claude_md(self):
        self.profile.parent.mkdir(parents=True)
        self.profile.write_text(
            "* **About me:** Zoë {dev}\n* **Role:** [YOUR_ROLE]\n", encoding="utf-8"
        )
        self.assertNotIn("Your profile is empty", self.call())
        text = self.read("CLAUDE.md")
        self.assertIn("* **About me:** Zoë {dev}", text)
        self.assertNotIn("[YOUR_", text)

    def test_unfilled_profile_leaves_no_placeholders(self):
        for create in (lambda: None, profile.create_profile):
            create()
            self.assertEqual(profile.read_profile(), "")
        self.assertIn("Your profile is empty", self.call())
        text = self.read("CLAUDE.md")
        self.assertNotIn("[YOUR_", text)
        self.assertNotIn("Who I am", text)

    def test_extra_skills_come_only_from_the_profile(self):
        for text in (self.call(), self.call(), self.read("CLAUDE.md")):
            self.assertNotRegex(text.lower(), "caveman|grill|active skills")
        (self.project / "CLAUDE.md").unlink()
        (self.project / ".claude").rename(self.project / "old")
        self.profile.parent.mkdir(parents=True, exist_ok=True)
        self.profile.write_text(
            "* **About me:** Zoë\n\n**Skills:**\nActivate grill-me.\n", encoding="utf-8"
        )
        self.call()
        self.assertIn("**Skills:**\nActivate grill-me.", self.read("CLAUDE.md"))

    def run_install(self, fail=None, missing=(), running=False):
        calls = []

        def run(cmd, **kwargs):
            calls.append(cmd)
            failed = fail is not None and fail in cmd
            return mock.Mock(returncode=int(failed), stdout="/tools/bin\n", stderr="boom")

        def which(name, path=None):
            return None if name in missing else f"{path or '/bin'}/{name}"

        with (
            mock.patch.dict(os.environ),
            mock.patch.object(install.subprocess, "run", run),
            mock.patch.object(install.shutil, "which", which),
            mock.patch.object(install, "open", mock.Mock(
                side_effect=PermissionError if running else None), create=True),
            mock.patch("builtins.print"),
        ):
            os.environ.pop("UV", None)
            install.install()
        return calls

    def test_install_registers_the_server_and_keeps_the_profile(self):
        calls = self.run_install()
        self.assertEqual(
            calls[-1],
            ["/bin/claude", "mcp", "add", "--scope", "user", "daddyshome", "--",
             "/tools/bin/daddyshome"],
        )
        self.assertTrue((self.skill / "SKILL.md").exists())
        self.assertTrue((self.skill / "reference" / "mvp-gates.md").exists())
        self.profile.write_text("mine", encoding="utf-8")
        self.run_install()
        self.assertEqual(self.profile.read_text(encoding="utf-8"), "mine")

    def test_install_works_when_nothing_was_registered_before(self):
        self.assertIn("add", self.run_install(fail="remove")[-1])

    def test_install_stops_on_problems(self):
        for problem in ({"fail": "install"}, {"fail": "add"},
                        {"missing": ["uv"]}, {"missing": ["claude"]}):
            with self.subTest(problem), self.assertRaises(SystemExit) as caught:
                self.run_install(**problem)
            self.assertIsInstance(caught.exception.code, str)

    def test_install_changes_nothing_while_the_server_runs(self):
        with mock.patch.object(install, "_run", return_value="/tools/bin") as run:
            with self.assertRaisesRegex(SystemExit, "taskkill"):
                self.run_install(running=True)
        self.assertEqual([call.args[1:] for call in run.call_args_list], [("tool", "dir", "--bin")])
        self.assertFalse(self.skill.exists())

    def test_install_refuses_to_replace_the_copy_it_runs_from(self):
        (self.project / "uv-receipt.toml").write_text("", encoding="utf-8")
        with mock.patch.object(sys, "prefix", str(self.project)):
            with self.assertRaisesRegex(SystemExit, "--isolated"):
                self.run_install()

    def test_install_uses_the_source_it_was_started_from(self):
        repo = "https://github.com/TheJegede/daddyshome"
        git = {"url": repo, "vcs_info": {"vcs": "git", "commit_id": "abc"}}
        branch = {"url": repo, "vcs_info": {"vcs": "git", "requested_revision": "dev"}}
        cases = [
            (git, f"daddyshome @ git+{repo}"),
            (branch, f"daddyshome @ git+{repo}@dev"),
            ({"url": "file:///x/y", "dir_info": {}}, "daddyshome @ file:///x/y"),
        ]
        for data, expected in cases:
            dist = mock.Mock(read_text=lambda name, d=data: json.dumps(d))
            with mock.patch.object(install, "distribution", return_value=dist):
                self.assertEqual(install.install_source(), expected)


if __name__ == "__main__":
    unittest.main()
