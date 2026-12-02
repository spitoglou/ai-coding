## 1. Implementation
- [x] 1.1 Tests: handwrite-shaped project (plugins, env, permissions, PreToolUse hook) through an update; no-baseline update; `--check`; merge rules (refresh, conflict, `--prefer-core`, project removal, new core entry)
- [x] 1.2 `merge_settings(base, core, project, prefer_core)` three-way merge in `install.py`
- [x] 1.3 `do_install()` merges `settings.json`, records `settings.core.json`, reports conflicts; `--prefer-core` flag
- [x] 1.4 `do_check()` shows the merge and its conflicts and ignores `settings.core.json`
- [x] 1.5 `GETTING_STARTED.md`, README, `install.py` docstring and CHANGELOG
