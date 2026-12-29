"""
settings.py — Write .claude/settings.json with scoped permissions.

Policy:
- Ask: anything that installs, deploys, publishes, pushes or calls the network
- Deny: a few destructive commands
- No allow list: Claude Code already runs read-only commands inside the project
  without asking, and everything else follows the permission mode the user picked
"""

import json
from pathlib import Path


SETTINGS = {
    "permissions": {
        "ask": [
            "Bash(git push *)",
            "Bash(npm install *)",
            "Bash(npm publish *)",
            "Bash(npm run deploy*)",
            "Bash(yarn add *)",
            "Bash(yarn deploy*)",
            "Bash(pip install *)",
            "Bash(pip3 install *)",
            "Bash(python -m pip install *)",
            "Bash(vercel *)",
            "Bash(curl *)",
            "Bash(wget *)",
        ],
        "deny": [
            "Bash(rm -rf *)",
            "Bash(sudo rm *)",
            "Bash(git push --force *)",
            "Bash(truncate *)",
        ],
    },
    "env": {
        "DISABLE_PROMPT_CACHING": "false",
    },
    "includeCoAuthoredBy": True,
    "cleanupPeriodDays": 30,
}


def write_settings_json(claude_dir: Path) -> None:
    """Write settings.json to .claude/ directory."""
    settings_path = claude_dir / "settings.json"
    settings_path.write_text(json.dumps(SETTINGS, indent=2), encoding="utf-8")
