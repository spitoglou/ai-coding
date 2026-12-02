## ADDED Requirements
### Requirement: Profile import verified
The `/adapt` command SHALL state that the `@.claude/project.md` import in `CLAUDE.md`
must be bare, never inside backticks or a code block, and SHALL end by running
`adapt.py --check-import`. That check SHALL exit 0 only when `CLAUDE.md` holds an
`@.claude/project.md` import outside every code span and code block, SHALL otherwise
exit 1 naming the reason, and SHALL write nothing.

#### Scenario: Bare import
- **WHEN** `CLAUDE.md` has the line `@.claude/project.md`
- **THEN** `--check-import` exits 0

#### Scenario: Import in backticks
- **WHEN** the only import in `CLAUDE.md` is written as `` `@.claude/project.md` ``
- **THEN** `--check-import` exits 1 and says the import sits in backticks

#### Scenario: Import in a code block
- **WHEN** the only import line is inside a fenced code block
- **THEN** `--check-import` exits 1 and says the import sits in a code block

#### Scenario: No import
- **WHEN** `CLAUDE.md` is missing or does not mention `@.claude/project.md`
- **THEN** `--check-import` exits 1 and says so
