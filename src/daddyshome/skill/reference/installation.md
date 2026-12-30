# Installation

On Windows, macOS or Linux, with uv and git installed:

```
uvx --isolated --refresh --from git+https://github.com/TheJegede/daddyshome daddyshome install
```

Then fill in `~/.claude/daddyshome/profile.md` and restart Claude Code.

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
| `~/.claude/daddyshome/profile.md` | Global | Your details, added to each new `CLAUDE.md` |
