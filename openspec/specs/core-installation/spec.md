# core-installation Specification

## Purpose
TBD - created by archiving change fix-install-check-first-install. Update Purpose after archive.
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

