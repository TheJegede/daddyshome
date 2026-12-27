# Installation

On Windows, run `install.ps1` from the cloned repo. By hand:

```bash
cd /path/to/daddyshome
cp src/server.template.py src/server.py   # then fill in your details
pip install "mcp>=1.0,<2"
claude mcp add --scope user daddyshome python /path/to/daddyshome/src/server.py
```

Then in Claude Code, `/daddyshome` or saying "daddy's home" triggers this skill + MCP.

## Files owned by daddyshome

| File | Scope | Purpose |
|------|-------|---------|
| `.claude/settings.json` | Project | Permission rules |
| `.claude/.daddyshome` | Project | First-run marker + metadata |
| `.claude/mvp/mvp-{N}/tasks.md` | Project | Task checklist per MVP |
| `.claude/mvp/mvp-{N}/status.json` | Project | Machine-readable MVP status |
| `.claude/mvp/mvp-{N}/notes.md` | Project | Free-form notes |
| `CLAUDE.md` | Project | Behavior rules + context |
| `MEMORY.md` | Project | Decision log + session history |
| `ERRORS.md` | Project | Failure log |
| `~/.claude/MEMORY.md` | Global | Cross-project session history |
