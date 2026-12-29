"""
profile.py — Who the user is and what they work with, for CLAUDE.md.
Lives in ~/.claude/daddyshome/profile.md, so updates never overwrite it.
"""

import re
from pathlib import Path

PROFILE_PATH = Path.home() / ".claude" / "daddyshome" / "profile.md"

PROFILE_TEMPLATE = """\
* **About me:** [YOUR_NAME]
* **Role:** [YOUR_ROLE — e.g. Senior Backend Engineer, AI Engineer]
* **Background in:** [YOUR_BACKGROUND — e.g. Computer Science, 5 years Python]
* **Strong in:** [YOUR_STRENGTHS — e.g. REST APIs, PostgreSQL, Docker]

**Lock your tech stack:**
* [YOUR_STACK — e.g. Cloud: AWS Lambda / GCP Cloud Run]
* [YOUR_STACK — e.g. Language: Python 3.11 / TypeScript]
* [YOUR_STACK — e.g. Framework: FastAPI / Next.js]
* [YOUR_STACK — e.g. DB: PostgreSQL / Redis]
"""

SECTION = """\
**Who I am and what I know:**
Adjust the depth of every response to match this. Never over-explain what I already know. Never skip context I need.

{profile}

"""


def create_profile() -> bool:
    """Write the blank profile. False if there already is one."""
    if PROFILE_PATH.exists():
        return False
    PROFILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROFILE_PATH.write_text(PROFILE_TEMPLATE, encoding="utf-8")
    return True


def read_profile() -> str:
    """The filled-in part of the profile, or "" if nothing is filled in."""
    if not PROFILE_PATH.exists():
        return ""
    text = PROFILE_PATH.read_text(encoding="utf-8-sig", errors="replace")
    lines = [line for line in text.splitlines() if "[YOUR_" not in line]
    # Drop headings such as "**Lock your tech stack:**" that have nothing under them
    kept = re.sub(r"^\*\*[^*\n]+:\*\*\s*(?=^\*\*[^*\n]+:\*\*\s*$|\Z)", "", "\n".join(lines), flags=re.M)
    return kept.strip()


def profile_section() -> str:
    profile = read_profile()
    return SECTION.format(profile=profile) if profile else ""
