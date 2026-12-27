"""
memory.py — Read and append to MEMORY.md files.
Project-level: {project_path}/MEMORY.md
Global: ~/.claude/MEMORY.md
"""

import codecs
import locale
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

GLOBAL_CLAUDE_DIR = Path.home() / ".claude"
GLOBAL_MEMORY_PATH = GLOBAL_CLAUDE_DIR / "MEMORY.md"

# Older versions wrote files in this encoding instead of UTF-8
LEGACY_ENCODING = locale.getpreferredencoding(False)
codecs.register_error(
    "legacy", lambda e: (e.object[e.start:e.end].decode(LEGACY_ENCODING), e.end)
)

GLOBAL_MEMORY_TEMPLATE = """\
# ~/.claude/MEMORY.md — Global Decision Log

Tracks cross-project learnings and session history.

---

## Project History

<!-- daddyshome appends entries here -->

---

## Cross-Project Learnings

<!-- Log patterns, recurring fixes, architecture decisions that span projects -->

"""


def to_utf8(path: Path) -> bool:
    """Convert a file written by an older version. True if it was changed."""
    if not path.exists():
        return False
    raw = path.read_bytes()
    if b"\0" in raw:  # UTF-16 or binary, not ours
        return False
    try:
        # Only the bytes that are not valid UTF-8 go through the old encoding
        converted = raw.decode("utf-8", errors="legacy").encode("utf-8")
    except UnicodeError:
        return False
    if converted == raw:
        return False
    path.write_bytes(converted)
    return True


def read_memory(project_path: Path, max_lines: int = 30) -> Optional[str]:
    """
    Read last N lines of MEMORY.md for briefing.
    Returns snippet or None.
    """
    memory_path = project_path / "MEMORY.md"
    if not memory_path.exists():
        return None

    try:
        text = memory_path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        # Find last session entry
        session_start = None
        for i, line in enumerate(reversed(lines)):
            if line.startswith(("## Session ", "### Session ")):
                session_start = len(lines) - i - 1
                break

        if session_start is not None:
            snippet = "\n".join(lines[session_start:session_start + max_lines])
        else:
            # Nothing but the untouched template: no notes yet
            body = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
            if not re.search(r"^(?!#|---|\*\*(Project|Initialized):).*\S", body, re.MULTILINE):
                return None
            # Fall back to last N lines
            snippet = "\n".join(lines[-max_lines:])

        return snippet.strip() if snippet.strip() else None
    except Exception:
        return None


def _append(path: Path, text: str) -> None:
    to_utf8(path)
    with path.open("a", encoding="utf-8") as f:
        f.write(text)


def append_session(project_path: Path, notes: str) -> None:
    """Append a session entry to project MEMORY.md, where read_memory finds it."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    _append(project_path / "MEMORY.md", f"\n\n### Session {now}\n\n{notes}\n")


def append_global_memory(entry: str) -> None:
    """Append entry to global ~/.claude/MEMORY.md."""
    GLOBAL_CLAUDE_DIR.mkdir(parents=True, exist_ok=True)

    if not GLOBAL_MEMORY_PATH.exists():
        GLOBAL_MEMORY_PATH.write_text(GLOBAL_MEMORY_TEMPLATE, encoding="utf-8")

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    _append(GLOBAL_MEMORY_PATH, f"\n- [{now}] {entry}")
