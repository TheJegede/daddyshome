# daddyshome

Claude Code MCP — one command to initialize or resume any project session.

Type `daddyshome` in Claude Code. That's it.

---

## What it does

**First run** (no `.claude/` or `CLAUDE.md` detected):

- Creates `.claude/settings.json` that asks before pushing, deploying or installing
- Writes `CLAUDE.md` with your rules and auto-filled project context
- Creates `MEMORY.md` and `ERRORS.md` for decision and failure logging
- Updates `~/.claude/MEMORY.md` global session history
- Runs `git init` if no repo exists
- Scans for your PRD or implementation plan and generates `.claude/mvp/` structure

**Returning run** (`.claude/` or `CLAUDE.md` already exists):

- Reads last session from `MEMORY.md`
- Generates the MVP structure if you have added a PRD since the first run
- Checks MVP gate status and warns if gates are incomplete
- Prints a structured briefing so you pick up exactly where you left off

---

## Install

You need [Claude Code](https://code.claude.com/docs), [git](https://git-scm.com) and [uv](https://docs.astral.sh/uv/getting-started/installation/). Then run this on macOS, Linux or Windows:

```
uvx --isolated --refresh --from git+https://github.com/TheJegede/daddyshome daddyshome install
```

It installs the server, registers it with Claude Code for all projects, and adds the skill to `~/.claude/skills/daddyshome/`. Python is included: uv downloads it if you don't have it.

Next:

1. Open `~/.claude/daddyshome/profile.md` and fill in your name, role and tech stack. It goes into the `CLAUDE.md` of every project you initialize. Lines you leave blank are skipped. You can add your own rules there too, such as skills to turn on in every session.
2. Restart Claude Code, open any project and type `daddyshome`.

**Update:** quit Claude Code and run the same command again. Your profile is kept.

**Coming from the old `install.ps1`?** Run the command above. It replaces the old registration. Copy your details from `src/server.py` into `~/.claude/daddyshome/profile.md`; the clone is no longer needed after that.

**Uninstall:**

```
claude mcp remove --scope user daddyshome
uv tool uninstall daddyshome
```

Then delete `~/.claude/skills/daddyshome/` and `~/.claude/daddyshome/`.

---

## Usage

```
daddyshome
daddy's home
/daddyshome
```

All three work.

Before you stop, say `save session`. Claude writes a short summary to `MEMORY.md`, and the next `daddyshome` run shows it.

---

## MVP task tracking

daddyshome parses your PRD or implementation plan and scaffolds a gated MVP structure:

```
.claude/mvp/
├── mvp-1/
│   ├── tasks.md      # Claude tracks checkboxes here
│   ├── status.json   # auto-updated on each run
│   └── notes.md
└── mvp-2/            # locked until mvp-1 complete
    ├── tasks.md
    ├── status.json
    └── notes.md
```

Mark tasks done directly in `tasks.md`:

```markdown
- [x] Set up database schema
- [ ] Build API layer
```

When all tasks in MVP N are checked, MVP N+1 unlocks automatically on the next `daddyshome` run.

---

## Project structure after first run

```
your-project/
├── .claude/
│   ├── settings.json
│   ├── .daddyshome
│   └── mvp/
├── CLAUDE.md
├── MEMORY.md
└── ERRORS.md
```

---

## Requirements

- Windows, macOS or Linux
- Claude Code
- uv and git

---

## Files

```
daddyshome/
├── src/daddyshome/
│   ├── server.py       # MCP server and file templates
│   ├── install.py      # `daddyshome install`
│   ├── profile.py      # your details, from ~/.claude/daddyshome/profile.md
│   ├── scanner.py      # token-conscious codebase + PRD scanner
│   ├── mvp.py          # MVP structure generator + status tracker
│   ├── settings.py     # settings.json writer
│   ├── memory.py       # MEMORY.md read/write
│   └── skill/          # Claude Code skill wrapper
├── tests/
├── pyproject.toml
└── README.md
```

Run the tests from a clone:

```
uv run python -m unittest discover tests
```

To try your own changes in Claude Code, run `uvx --isolated --refresh --from . daddyshome install` in the clone.

---

## License

[MIT](LICENSE)
