# development-tooling Specification

## Purpose
How this repository's own development environment is declared, so a fresh clone gets its test and release tools from `uv sync` without warnings. It covers the kit's repository only; nothing here is installed into target projects.
## Requirements
### Requirement: Dev dependencies in a standard dependency group
The repository SHALL declare its development tools (pytest, commitizen) in the PEP 735
`[dependency-groups] dev` table of `pyproject.toml`, not in the deprecated
`[tool.uv] dev-dependencies`, so that uv installs them by default without a deprecation
warning.

#### Scenario: Syncing the development environment
- **WHEN** `uv sync` runs in a fresh clone
- **THEN** pytest and commitizen are installed and uv prints no deprecation warning

#### Scenario: Running the suite
- **WHEN** `uv run pytest` runs
- **THEN** the suite runs and uv prints no deprecation warning

