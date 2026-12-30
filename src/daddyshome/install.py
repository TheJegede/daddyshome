"""
install.py — `daddyshome install`: set everything up for Claude Code.
Works the same on Windows, macOS and Linux.
"""

import json
import os
import shutil
import subprocess
import sys
from importlib.metadata import distribution
from pathlib import Path

from .profile import PROFILE_PATH, create_profile

SKILL_PATH = Path.home() / ".claude" / "skills" / "daddyshome"
REPO = "git+https://github.com/TheJegede/daddyshome"


def install_source() -> str:
    """Where this copy came from, so a branch or a local clone installs itself."""
    try:
        origin = json.loads(distribution("daddyshome").read_text("direct_url.json"))
    except Exception:
        return f"daddyshome @ {REPO}"
    url = origin["url"]
    vcs = origin.get("vcs_info")
    if vcs:
        url = f"{vcs['vcs']}+{url}"
        if vcs.get("requested_revision"):
            url += f"@{vcs['requested_revision']}"
    return f"daddyshome @ {url}"


def _run(*cmd: str, problem: str) -> str:
    result = subprocess.run(
        list(cmd), capture_output=True, encoding="utf-8", errors="replace"
    )
    if result.returncode != 0:
        raise SystemExit(f"FAILED: {problem}\n{result.stderr or result.stdout}")
    return result.stdout.strip()


def install() -> None:
    # Once installed, plain uvx reuses that copy, and Windows cannot replace a running program
    if (Path(sys.prefix) / "uv-receipt.toml").exists():
        raise SystemExit(
            "FAILED: the installed copy cannot replace itself. Run this instead:\n"
            f"uvx --isolated --refresh --from {REPO} daddyshome install"
        )
    uv = os.environ.get("UV") or shutil.which("uv")
    if not uv:
        raise SystemExit("FAILED: uv was not found. See https://docs.astral.sh/uv/")
    claude = shutil.which("claude")
    if not claude:
        raise SystemExit("FAILED: Claude Code ('claude') was not found. Install it, then re-run.")

    bin_dir = _run(uv, "tool", "dir", "--bin", problem="uv has no tool folder")
    current = shutil.which("daddyshome", path=bin_dir)
    if current:
        try:
            open(current, "r+b").close()
        except PermissionError:
            # Windows locks running programs, and uv would delete half the install before failing
            raise SystemExit(
                "FAILED: daddyshome is running, so it cannot be updated. Nothing was changed.\n"
                "Quit Claude Code, or run this to stop only daddyshome, then re-run the install:\n"
                "taskkill /f /im daddyshome.exe"
            )

    print("Installing the server...")
    # uvx runs from a cache that can be cleared, so give Claude Code a permanent copy
    _run(
        uv, "tool", "install", "--reinstall-package", "daddyshome", "--force", install_source(),
        problem="uv could not install daddyshome. If it is in use, quit Claude Code and re-run.",
    )
    server = shutil.which("daddyshome", path=bin_dir)
    if not server:
        raise SystemExit(f"FAILED: daddyshome is missing from {bin_dir}")

    print("Installing the skill...")
    shutil.copytree(Path(__file__).parent / "skill", SKILL_PATH, dirs_exist_ok=True)

    print("Registering with Claude Code...")
    # Fails when nothing is registered yet, which is fine
    subprocess.run(
        [claude, "mcp", "remove", "--scope", "user", "daddyshome"], capture_output=True
    )
    _run(
        claude, "mcp", "add", "--scope", "user", "daddyshome", "--", server,
        problem="Claude Code could not register the server",
    )

    created = create_profile()
    print("\nDone.")
    print(f"1. {'Fill in' if created else 'Check'} your details: {PROFILE_PATH}")
    print("2. Restart Claude Code, open a project and type: daddyshome")
