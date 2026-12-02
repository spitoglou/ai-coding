# Change: install.py merges .claude/settings.json on update instead of overwriting it

## Why
`install.py` copies the core's `.claude/settings.json` over the target's on every update.
Projects keep their own entries there: authenticator and handwrite carry security
plugins, `env` settings and a PreToolUse `block-ai-attribution.py` hook; kethea api-py a
second PreToolUse hook; surginurse-ai `.env` read-deny rules. Each update drops them
silently, and those projects have had to keep a manual "restore after update" step
(REQ-AIC-003, from REQ-HWRT-002/013, REQ-KAPI-004, REQ-SNAI-003, REQ-AIC-011).

**Cause:** `do_install()` treats `settings.json` as one more core file and copies it with
`shutil.copy2`, so the core owns the file wholesale even though projects legitimately
share it.

## What Changes
- On update, `settings.json` is merged three ways: the core's entries are refreshed and
  the project's own entries (plugins, env, permissions, hooks the core does not define)
  are kept. See `design.md` for the rules.
- After each install the core settings it applied are recorded as
  `.claude/settings.core.json`, the baseline that lets the next update tell a core entry
  the project never touched from one it changed or removed.
- Where the core and the project set the same value differently, the update reports it
  and keeps the project's value; `--prefer-core` takes the core's instead.
- `--check` shows `settings.json` as merged, lists any conflicts, and writes nothing.
- A `settings.json` that is not valid JSON is left untouched with a warning.
- `GETTING_STARTED.md` and the README describe the merge.

## Impact
- Affected specs: `core-installation`
- Affected code: `install.py`, `tests/test_install_settings_merge.py`
- User-visible: targets get a new tracked file, `.claude/settings.core.json`. Targets
  installed before this change have no baseline on their first merged update, so a value
  both sides set differently is reported as a conflict and the project's is kept.
