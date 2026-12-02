# definition-validation Specification

## Purpose
`validate_frontmatter.py` turns agent and command definitions that Claude Code would silently fail to load into loud errors at install time and at every session start, and repairs the one known generator of such definitions, the command files `openspec init` writes. It never rewrites a definition it did not recognise as generated; those are only reported.
## Requirements
### Requirement: OpenSpec-generated command frontmatter repaired
`validate_frontmatter.py --fix` SHALL, before validating, rewrite the frontmatter of each
command under `.claude/commands/openspec/` whose content carries the
`<!-- OPENSPEC:START -->` marker, removing the `name`, `category` and `tags` keys and
keeping every other line, the body and the file's newline style. It SHALL NOT modify any
other file. `bootstrap.py` SHALL run the validator with `--fix`.

#### Scenario: Freshly generated OpenSpec commands
- **WHEN** `.claude/commands/openspec/apply.md` has the frontmatter `openspec init --tools claude` generates
- **THEN** after `--fix` its frontmatter holds only `description`, its body is unchanged, and the validator passes

#### Scenario: Already repaired
- **WHEN** `--fix` runs on a file that has only supported keys
- **THEN** the file is not rewritten

#### Scenario: Hand-written command with an unsupported key
- **WHEN** a command without the OpenSpec marker has a `name` key
- **THEN** `--fix` leaves the file unchanged and the validator reports the key

#### Scenario: Session start
- **WHEN** bootstrap runs in a repository with freshly generated OpenSpec commands
- **THEN** the commands are repaired and pass the validator

