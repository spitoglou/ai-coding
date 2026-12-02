"""install.py merges .claude/settings.json on update instead of overwriting it.

Projects add their own plugins, env and hooks to settings.json (authenticator,
handwrite, kethea api-py, surginurse-ai); an overwrite dropped them silently.
"""

import importlib.util
import json
import subprocess
from pathlib import Path

from conftest import REPO_ROOT

_spec = importlib.util.spec_from_file_location("install", REPO_ROOT / "install.py")
install = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(install)

CORE_SESSION_START = {
    "hooks": [{"type": "command", "command": "uv run --script .claude/hooks/session_start.py"}]
}
ATTRIBUTION_HOOK = {
    "matcher": "Bash|PowerShell",
    "hooks": [{
        "type": "command",
        "command": 'uv run --script "$CLAUDE_PROJECT_DIR/.claude/hooks/block-ai-attribution.py"',
    }],
}


def run_install(target: Path, *flags: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["uv", "run", "--script", "install.py", *flags, str(target)],
        cwd=REPO_ROOT, capture_output=True, text=True, encoding="utf-8",
    )


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_update_keeps_project_plugins_env_and_hooks(tmp_path: Path):
    """The handwrite/authenticator shape survives an update."""
    target = tmp_path / "app"
    target.mkdir()
    r1 = run_install(target)
    assert r1.returncode == 0, r1.stderr
    settings = target / ".claude/settings.json"
    assert (target / ".claude/settings.core.json").exists()

    data = load(settings)
    data["hooks"]["PreToolUse"] = [ATTRIBUTION_HOOK]
    data["enabledPlugins"] = {"security-guidance@claude-plugins-official": True}
    data["env"] = {"SG_DUAL_OR": "on"}
    data["permissions"] = {"deny": ["Read(./.env)"]}
    settings.write_text(json.dumps(data, indent=2), encoding="utf-8")

    r2 = run_install(target)
    assert r2.returncode == 0, r2.stderr
    merged = load(settings)
    assert merged["hooks"]["PreToolUse"] == [ATTRIBUTION_HOOK]
    assert merged["enabledPlugins"] == {"security-guidance@claude-plugins-official": True}
    assert merged["env"] == {"SG_DUAL_OR": "on"}
    assert merged["permissions"] == {"deny": ["Read(./.env)"]}
    # The core hook is still there, exactly once.
    assert merged["hooks"]["SessionStart"] == [CORE_SESSION_START]


def test_update_from_overwriting_installer_has_no_baseline(tmp_path: Path):
    """A target installed before the merge existed carries no settings.core.json."""
    target = tmp_path / "app"
    (target / ".claude").mkdir(parents=True)
    project = {"hooks": {"SessionStart": [CORE_SESSION_START], "PreToolUse": [ATTRIBUTION_HOOK]},
               "env": {"SG_DUAL_OR": "on"}}
    (target / ".claude/settings.json").write_text(json.dumps(project), encoding="utf-8")

    r = run_install(target)
    assert r.returncode == 0, r.stderr
    merged = load(target / ".claude/settings.json")
    assert merged["hooks"]["SessionStart"] == [CORE_SESSION_START]
    assert merged["hooks"]["PreToolUse"] == [ATTRIBUTION_HOOK]
    assert merged["env"] == {"SG_DUAL_OR": "on"}


def test_check_reports_merge_and_writes_nothing(tmp_path: Path):
    target = tmp_path / "app"
    target.mkdir()
    assert run_install(target).returncode == 0
    settings = target / ".claude/settings.json"
    data = load(settings)
    data["env"] = {"SG_DUAL_OR": "on"}
    settings.write_text(json.dumps(data), encoding="utf-8")
    # Project additions alone leave nothing for an update to change.
    r = run_install(target, "--check")
    assert r.returncode == 0, r.stderr
    assert "up to date" in r.stdout
    assert "settings.json (overwritten)" not in r.stdout
    assert "settings.core.json" not in r.stdout

    # Without a baseline the missing core hook would be merged back in.
    (target / ".claude/settings.core.json").unlink()
    del data["hooks"]
    settings.write_text(json.dumps(data), encoding="utf-8")
    before = settings.read_bytes()
    r = run_install(target, "--check")
    assert r.returncode == 0, r.stderr
    assert "~ settings.json (merged" in r.stdout
    assert settings.read_bytes() == before


def test_invalid_project_settings_left_untouched(tmp_path: Path):
    target = tmp_path / "app"
    (target / ".claude").mkdir(parents=True)
    settings = target / ".claude/settings.json"
    settings.write_text('{"hooks": {', encoding="utf-8")

    r = run_install(target)
    assert r.returncode == 0, r.stderr
    assert settings.read_text(encoding="utf-8") == '{"hooks": {'
    assert "not valid JSON" in r.stderr
    # Nothing was applied, so no baseline claims otherwise.
    assert not (target / ".claude/settings.core.json").exists()


# --- merge_settings: the three-way rules -------------------------------------

def test_core_hook_refreshed_when_core_changes_it():
    base = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "old"}]}]}}
    core = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "new"}]}]}}
    project = {"hooks": {**base["hooks"], "PreToolUse": [ATTRIBUTION_HOOK]}}
    merged, conflicts = install.merge_settings(base, core, project)
    assert merged["hooks"]["SessionStart"] == core["hooks"]["SessionStart"]
    assert merged["hooks"]["PreToolUse"] == [ATTRIBUTION_HOOK]
    assert conflicts == []


def test_project_hook_added_inside_core_group_survives_refresh():
    old = {"type": "command", "command": "old"}
    new = {"type": "command", "command": "new"}
    mine = {"type": "command", "command": "mine"}
    base = {"hooks": {"SessionStart": [{"hooks": [old]}]}}
    core = {"hooks": {"SessionStart": [{"hooks": [new]}]}}
    project = {"hooks": {"SessionStart": [{"hooks": [old, mine]}]}}
    merged, _ = install.merge_settings(base, core, project)
    assert merged["hooks"]["SessionStart"] == [{"hooks": [mine, new]}]


def test_conflicting_value_keeps_project_and_is_reported():
    base = {"env": {"X": "1"}}
    core = {"env": {"X": "2"}}
    project = {"env": {"X": "3"}}
    merged, conflicts = install.merge_settings(base, core, project)
    assert merged["env"]["X"] == "3"
    assert [c[0] for c in conflicts] == ["env.X"]

    merged, conflicts = install.merge_settings(base, core, project, prefer_core=True)
    assert merged["env"]["X"] == "2"
    assert len(conflicts) == 1


def test_core_change_applies_where_project_left_core_value():
    merged, conflicts = install.merge_settings({"env": {"X": "1"}}, {"env": {"X": "2"}},
                                               {"env": {"X": "1"}})
    assert merged == {"env": {"X": "2"}}
    assert conflicts == []


def test_core_entry_the_project_removed_stays_removed():
    base = {"hooks": {"SessionStart": [CORE_SESSION_START]}}
    merged, _ = install.merge_settings(base, base, {"hooks": {}})
    assert merged == {"hooks": {}}


def test_new_core_entry_added():
    core = {"hooks": {"SessionStart": [CORE_SESSION_START]}, "env": {"NEW": "1"}}
    merged, _ = install.merge_settings({"hooks": {"SessionStart": [CORE_SESSION_START]}},
                                       core, {"hooks": {"SessionStart": [CORE_SESSION_START]}})
    assert merged["env"] == {"NEW": "1"}


def test_without_baseline_differing_value_is_a_conflict():
    merged, conflicts = install.merge_settings(None, {"env": {"X": "2"}}, {"env": {"X": "3"}})
    assert merged == {"env": {"X": "3"}}
    assert [c[0] for c in conflicts] == ["env.X"]
