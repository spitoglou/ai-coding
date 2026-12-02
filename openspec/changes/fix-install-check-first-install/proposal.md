# Change: install.py --check previews a first install instead of crashing

## Why
`uv run --script install.py --check <repo>` raised `FileNotFoundError` on any repository
without a `.claude/` directory, so the check-first flow every install is told to follow
worked only for updates (REQ-AIC-009, seen in edu_streamlit and kethea/api-py).

**Cause:** `do_check()` hands `<repo>/.claude` straight to `diff_tree()`, which builds a
`filecmp.dircmp` over it. `dircmp` lists both directories eagerly, and `os.listdir` on the
missing target raises before any comparison happens.

## What Changes
- `do_check()` detects a target with no `.claude/` and reports it as a first install:
  every top-level core item is listed as added, project-owned names (`reports`,
  `project.md`, `settings.local.json`) are not, and the exit code is 0.
- `--check` still writes nothing.

## Impact
- Affected specs: `core-installation` (new capability)
- Affected code: `install.py`, `tests/test_bootstrap_install.py`
