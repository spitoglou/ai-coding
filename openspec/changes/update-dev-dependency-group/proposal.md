# Change: Declare dev dependencies in [dependency-groups] instead of tool.uv.dev-dependencies

## Why
`pyproject.toml` declares commitizen and pytest under `[tool.uv] dev-dependencies`, which
uv has deprecated. Every `uv` command in this repository prints
"The `tool.uv.dev-dependencies` field ... is deprecated ... use `dependency-groups.dev`
instead", and the field will be removed in a future uv release, at which point the dev
tools would stop installing (REQ-AIC-005, found under REQ-AIC-002).

## What Changes
- Move the two dev dependencies to the standard PEP 735 `[dependency-groups] dev`, which
  uv installs by default, and drop the `[tool.uv]` table.
- Re-lock `uv.lock`.

## Impact
- Affected specs: `development-tooling` (new capability)
- Affected code: `pyproject.toml`, `uv.lock`
- No change for consumers of the kit: `install.py` does not ship `pyproject.toml`.
  `adapt.py` already reads both forms when it detects a target's type checker.
