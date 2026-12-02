# Getting Started with AI Coding Infrastructure

This guide introduces the three core subsystems and walks you through your first workflow.

## System Overview

### 1. Agent Coordination

Located in `.claude/skills/agent-coordination/`, this system orchestrates specialized AI agents:

- **15 Agents** - Each with specific expertise (code-quality, security-engineer, architect, etc.)
- **Registry** - Tracks all completed work in `_registry.md`
- **Tech Debt** - Tracks deferred improvements in `_tech-debt.md`
- **Reports** - Organized by category in `.claude/reports/`

### 2. Design System

Located in `.claude/skills/design/`, provides consistent UI/UX:

- **Brand Colors** - For UI elements (buttons, cards, navigation)
- **Data Colors** - For visualizations (charts, graphs, metrics)
- **Components** - Pre-defined patterns for buttons, cards, data displays

### 3. OpenSpec

Located in `openspec/`, enables spec-driven development:

- **Specs** - Define what IS built (`openspec/specs/`)
- **Changes** - Propose what SHOULD change (`openspec/changes/`)
- **Workflow** - Proposal → Implementation → Archive

> **Note:** `openspec/` is **not committed** with this toolkit — it's
> git-ignored and generated per-project. If it's missing, initialize it in your
> project root with `npx openspec init` (or `openspec init`). Until then, the
> OpenSpec commands and the `openspec/AGENTS.md` references below are inactive.

## Your First Workflow: Code Review

Run a code review using the code-quality agent:

```
/agents:review .
```

This will:
1. Invoke the code-quality agent in review mode
2. Analyze the specified files
3. Generate a report in `.claude/reports/review/`
4. Update the registry

## Understanding Reports

Reports are the knowledge transfer mechanism. Each report includes:

- **Header** - Agent, date, status, scope
- **Findings** - Organized by severity
- **Recommendations** - Actionable next steps

Browse existing reports:
```bash
ls .claude/reports/
cat .claude/reports/_registry.md
```

## Working with OpenSpec

When making significant changes:

1. **Check existing specs**: `openspec list --specs`
2. **Check active changes**: `openspec list`
3. **Create proposal**: `/openspec:proposal`
4. **After approval**: `/openspec:apply`
5. **After deployment**: `/openspec:archive`

## Core vs. Project Specifics

The toolkit is a **generic core** you never hand-edit, plus **one file** that
holds everything specific to your project. This lets you update the core in
place without losing your adaptations.

| Layer | Files | On update (`install.py`) |
|-------|-------|--------------------------|
| **Core** (toolkit-owned) | `agents/`, `commands/`, `skills/`, `hooks/`, scripts, `VERSION` | Overwritten |
| **Shared** | `settings.json` | Merged (see below) |
| **Specifics** (yours) | `.claude/project.md` | Preserved |
| **Runtime** (generated) | `reports/*`, `settings.local.json` | Preserved |
| **Your additions** | any file you add (e.g. `commands/my-cmd.md`) | Kept (never deleted) |

`.claude/project.md` is where the project's toolchain, architecture,
conventions, and domain live. Core files **reference** it instead of hard-coding
details, so an agent reads project specifics from there. See *Adapting to Your
Project* below.

### How `settings.json` is merged

`settings.json` holds both the core's entries (the `SessionStart` hook) and
yours (plugins, `env`, `permissions`, extra hooks such as a PreToolUse guard).
An update merges the two instead of overwriting:

- Your entries that the core does not define are kept as they are.
- Core entries are refreshed: a core hook whose command changed is replaced,
  and one the core dropped is removed.
- A core entry you deleted (for example the `SessionStart` hook, to disable
  it) stays deleted.
- Where you and the core set the same value differently, the update prints the
  key and keeps **your** value. Re-run with `--prefer-core` to take the core's.
- A `settings.json` that is not valid JSON is left untouched, with a warning.

To tell those cases apart, each install records the core settings it applied
in `.claude/settings.core.json`. Commit it with the rest of `.claude/`, and do
not edit it. Add your own hooks as their own entries rather than editing the
core's, so a core change never has to be weighed against yours.

## Installing into Your Project

This toolkit is designed to be ported into other projects. Two ways:

**From this repo, into a target project:**

```bash
uv run --script install.py /path/to/your-project        # install or update the core
uv run --script install.py --check /path/to/your-project  # preview what an update would change
```

This copies the core into the target, bootstraps runtime state, and adapts to
the project (see below). Re-run any time to pull core updates — your
`project.md`, reports, registries, and any files you added are never
overwritten, and your entries in `settings.json` are merged, not replaced.
`--check` shows a file-level preview first: `~` overwritten (or merged, for
`settings.json`, with any conflicts listed), `+` added, `=` your file left
untouched. It works on a first install too, listing what would be added.

**Manual copy:** copy `.claude/` into your project, then bootstrap:

```bash
uv run --script .claude/skills/agent-coordination/scripts/bootstrap.py
```

Bootstrap is idempotent — it seeds `_registry.md`/`_tech-debt.md` from their
templates, creates the report category directories, and runs `adapt.py`. The
installed core version is recorded in `.claude/VERSION`.

## Adapting to Your Project

Two passes keep `.claude/project.md` current:

1. **Deterministic** — `adapt.py` detects the toolchain (test/lint/type-check/
   build commands, package manager, project name) and (re)writes the managed
   `CORE:AUTODETECT` block. It runs automatically during bootstrap and every
   session, but writes `project.md` only when a detected value changes, in the
   file's own line endings, so an unchanged project stays clean in `git status`.
   It is safe to run by hand:

   ```bash
   uv run --script .claude/skills/agent-coordination/scripts/adapt.py
   ```

2. **Judgement-based** — the `/adapt` command has an agent read the repo and
   fill in the free-form **Project-specific notes** (architecture, conventions,
   domain). Run it once after install, and again (`/adapt --refresh`) when the
   project changes. It also makes sure `CLAUDE.md` imports the profile with a
   bare `@.claude/project.md` line. An import inside backticks or a code block
   is ignored by Claude Code, so `/adapt` ends by running
   `adapt.py --check-import`, which fails unless the import is live.

Only the managed block is regenerated; your notes below it are always preserved.
If an auto-detected command is wrong, record the correct one under *Toolchain
overrides* in `project.md` — it takes precedence.

## Self-Healing (SessionStart Hook)

`.claude/settings.json` registers a `SessionStart` hook
(`.claude/hooks/session_start.py`) that runs `bootstrap.py` at the start of
every Claude Code session. This keeps the runtime state (registries, report
directories) present even if `reports/` was cleaned or the toolkit was just
ported in — no manual bootstrap needed. It's idempotent and never blocks the
session. To disable, remove the `SessionStart` entry from `.claude/settings.json`.

All infrastructure scripts are Python, managed and run with **UV**: each is a
self-contained [PEP 723](https://peps.python.org/pep-0723/) script (inline
`requires-python`, no external dependencies), invoked as
`uv run --script <path>`. UV provisions the interpreter, so there is nothing to
`pip install` and no `python` vs `python3` difference across OSes — it works the
same on Linux, macOS, and Windows (native, WSL, or Git Bash). The only
prerequisite is [UV](https://docs.astral.sh/uv/), which the toolkit already
requires.

## Registry Workflow

Report entries are managed with helper scripts so the registry stays in the one
format the tooling expects (avoid hand-editing `_registry.md`):

```bash
SC=.claude/skills/agent-coordination/scripts

# Record a completed report (--name is the stem WITHOUT the date)
uv run --script $SC/add_report.py --category review --name review-src \
    --status Completed --summary "Peer review of src/" --scaffold

# Lint the registry (run by /agents:ci): bad rows, dates, links, missing files
uv run --script $SC/validate_registry.py

# Lint agent/command frontmatter (also run by bootstrap.py) — catches
# definitions that would silently fail to load
uv run --script $SC/validate_frontmatter.py
```

## Customization

- **Agent model:** each agent pins a default model in its frontmatter
  (`model: sonnet` in `.claude/agents/*.md`). Change that field to point an
  agent at a different model for your project.
- **Agent frontmatter:** only `name`, `description`, `tools`, `model`, and
  `color` are supported. Frontmatter is parsed as YAML, and a block that fails
  to parse is dropped silently — the agent never registers, and invoking it
  fails with `Agent type '<name>' not found`. The usual cause is an unquoted
  value containing `: ` (e.g. `description: Review. Modes: scan`), which YAML
  reads as a second mapping key; quote the value. Run `validate_frontmatter.py`
  after editing agents or commands.
- **Command frontmatter:** only `description`, `argument-hint`, `allowed-tools`,
  `model` and `disable-model-invocation` are supported.
- **OpenSpec's generated commands:** `openspec init --tools claude` writes
  `.claude/commands/openspec/*.md` with an unquoted `name: OpenSpec: Apply`
  and `category`/`tags` keys, which fail validation. You do not need to edit
  them: `bootstrap.py` (install and every session start) runs
  `validate_frontmatter.py --fix`, which drops those three keys from files that
  carry the `<!-- OPENSPEC:START -->` marker and leaves the rest of each file,
  including the block `openspec update` manages, as it was. No other file is
  ever rewritten; their problems are only reported.
- **Report categories:** add directories under `.claude/reports/` and a
  matching section in `_registry-template.md` to track new report types.

## Next Steps

- Explore agent definitions in `.claude/agents/`
- Try `/review-full` for comprehensive multi-level review
- Read the design system in `.claude/skills/design/SKILL.md`
- Check OpenSpec documentation in `openspec/AGENTS.md`

## Common Commands

| Command | Description |
|---------|-------------|
| `/agents:review [path]` | Code review |
| `/agents:security [path]` | Security scan |
| `/agents:coverage` | Test coverage |
| `/agents:ci` | Run CI pipeline (auto-detects project type) |
| `/test` | Run tests (auto-detects test runner) |
| `/release` | Version bump and release |
| `/rfc` | Create design document |
| `/debt` | View tech debt |
| `/archive` | Archive old reports |

## Project Type Support

The infrastructure auto-detects project type from config files:

| Config File | Project Type |
|-------------|--------------|
| `pyproject.toml` | Python (uses UV) |
| `package.json` | Node.js |
| `Cargo.toml` | Rust |
| `go.mod` | Go |

Scripts and commands adapt automatically to your project's toolchain.
