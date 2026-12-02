## Context
`settings.json` is shared: the core ships the SessionStart hook, projects add plugins,
env, permissions and further hooks. A two-way merge (union) cannot tell "the core changed
this" from "the project changed this", so a core hook whose command changes would stay
in the target next to its replacement, and both would run.

## Goals / Non-Goals
- Goals: project entries survive every update; core entries stay current; disagreements
  are visible.
- Non-Goals: merging any other core file; reformatting a target file that needs no change.

## Decisions
- **Three-way merge against a recorded baseline.** `base` is the core settings applied by
  the previous install (`.claude/settings.core.json`), `core` is the new core, `project`
  is the target's current file.
  - Mappings merge key by key, project key order first, new core keys appended.
  - A key only the project has is kept. A key only the core has is added, unless the
    baseline had it unchanged and the project deleted it, which is a deliberate removal
    (GETTING_STARTED tells users to delete the SessionStart entry to disable it).
  - A key the project kept at the baseline's value that the core has since dropped is
    removed.
  - Lists: an item the baseline had and the new core no longer has is dropped; a core
    item not in the project is appended unless the baseline had it (removed by the
    project). Hook matcher groups (objects with a `hooks` list) are paired by `matcher`
    and merged recursively, so a project hook added inside the core's group survives
    when the core's own hook in that group changes.
  - Scalars: equal, kept; project at baseline, core's value; core at baseline, project's
    value; otherwise a conflict, project's value kept unless `--prefer-core`.
- **No baseline** (targets installed by the overwriting installer): treated as an empty
  baseline, so the merge degrades to a union in which differing values are conflicts.
- **The baseline is tracked in the target**, written from the source bytes after every
  install, so a second machine merges against the same base.
- **Write only on change**, in the file's existing newline style, so an up-to-date target
  stays clean in `git status`.

## Alternatives considered
- Union merge without a baseline: simpler, but leaves stale core hooks running twice
  after any core hook change.
- Moving project entries to `settings.local.json`: that file is personal and git-ignored,
  so team-wide hooks and plugins do not belong there.

## Risks / Trade-offs
- A project that edits a core hook command in place keeps its edit and gets the core's
  new hook alongside. Mitigation: GETTING_STARTED says to add project hooks as their own
  entries rather than editing the core's.
