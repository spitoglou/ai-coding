# core-installation Specification

## Purpose
`install.py` copies the toolkit's generic `.claude/` core into a target repository and later updates it in place. Core files are overwritten, the shared `settings.json` is merged so a project's own entries survive, and what the project owns (`project.md`, reports, `settings.local.json`, files it adds) is never touched. `--check` previews a first install or an update without writing. What happens after the copy (bootstrap, adaptation) is covered by `project-adaptation` and `definition-validation`.
## Requirements
### Requirement: Preview of a first install
`install.py --check <target>` SHALL work on a target that has no `.claude/` directory yet:
it SHALL list every top-level core item as added, SHALL NOT list project-owned names
(`reports`, `project.md`, `settings.local.json`), SHALL exit 0, and SHALL write nothing.

#### Scenario: Target without .claude/
- **WHEN** `install.py --check` runs against a directory that has no `.claude/`
- **THEN** it reports a first install, lists the core items as added, and exits 0
- **AND** no `.claude/` directory is created

#### Scenario: Target with an up-to-date core
- **WHEN** `install.py --check` runs against a target whose core matches the source
- **THEN** it reports that the core is up to date and writes nothing

### Requirement: settings.json merged on update
On an update, `install.py` SHALL merge the core's `.claude/settings.json` into the
target's instead of overwriting it. Core entries SHALL be refreshed to the new core's
values, and a project's own `enabledPlugins`, `env`, `permissions` and hooks that the
core does not define SHALL be preserved. After each install `install.py` SHALL record the
core settings it applied as `.claude/settings.core.json`, the baseline for the next merge.

#### Scenario: Project plugins, env and a PreToolUse hook survive
- **WHEN** a target whose `settings.json` adds `enabledPlugins`, `env` entries and a PreToolUse hook is updated
- **THEN** those entries are unchanged and the core's SessionStart hook is present exactly once

#### Scenario: A core hook changes
- **WHEN** the new core replaces a hook command the baseline recorded and the project left untouched
- **THEN** the merged file carries the new command and not the old one

#### Scenario: Project removed a core entry
- **WHEN** the project deleted a core entry that the core has not changed since the baseline
- **THEN** the update does not add it back

#### Scenario: First merged update without a baseline
- **WHEN** a target has no `settings.core.json`
- **THEN** the core's entries are added where missing, the project's are kept, and no entry is duplicated

#### Scenario: Invalid project settings
- **WHEN** the target's `settings.json` is not valid JSON
- **THEN** it is left untouched and the update warns

### Requirement: Settings conflicts reported
Where the core and the project set the same value differently, the update SHALL report
each such key and keep the project's value, unless run with `--prefer-core`, which takes
the core's value. `install.py --check` SHALL report the same merge and conflicts without
writing.

#### Scenario: Conflicting value
- **WHEN** the baseline, the core and the project hold three different values for one key
- **THEN** the update names the key and keeps the project's value

#### Scenario: Told to prefer the core
- **WHEN** the same update runs with `--prefer-core`
- **THEN** the core's value is written and the key is still reported

#### Scenario: Preview
- **WHEN** `install.py --check` runs on a target whose settings differ from the core
- **THEN** it shows `settings.json` as merged, not overwritten, and writes nothing

