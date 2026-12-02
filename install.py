#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///
"""Install / update the AI Coding infrastructure into a target project.

Cross-platform replacement for install.sh. Copies the generic .claude/ core
into a target project, then bootstraps it. Project-owned files are NEVER
overwritten, so updating an existing install preserves local history and
adaptations:
    - reports/*            runtime registries and reports (only templates ship)
    - project.md           this project's specifics (adapt.py generates it)
    - settings.local.json  personal permissions (never copied out)

settings.json is shared, so it is merged rather than overwritten: the core's
entries are refreshed and the project's own plugins, env, permissions and hooks
are kept. The core settings each install applied are recorded in
settings.core.json, the baseline the next update merges against.

Usage:
    uv run --script install.py <target-project-dir>           install or update the core
    uv run --script install.py --check <target-project-dir>   preview what would change
    uv run --script install.py --prefer-core <target>         on a settings conflict, take the core's value

Re-run any time to pull core updates; adaptations in project.md survive.
"""

import argparse
import filecmp
import json
import shutil
import subprocess
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
SRC_CLAUDE = SRC_DIR / ".claude"

# Files/dirs that belong to the project, not the core: never copied/overwritten.
PRESERVED = {"reports", "project.md", "settings.local.json"}
REPORT_TEMPLATES = ("_registry-template.md", "_tech-debt-template.md")

# Shared between core and project: merged, never overwritten.
SETTINGS = "settings.json"
# The core settings the last install applied: the merge's common ancestor.
SETTINGS_BASELINE = "settings.core.json"

_MISSING = object()


def read_version() -> str:
    try:
        return (SRC_CLAUDE / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "unknown"


def diff_tree(left: Path, right: Path, rel: Path = Path(".")):
    """Yield (status, relpath) for core differences, skipping preserved names.

    status: 'changed' (differs), 'added' (in source only), 'kept' (target only).
    """
    ignore = list(PRESERVED | {SETTINGS_BASELINE}) if rel == Path(".") else []
    cmp = filecmp.dircmp(left, right, ignore=ignore)
    for name in cmp.diff_files:
        yield "changed", rel / name
    for name in cmp.left_only:
        yield "added", rel / name
    for name in cmp.right_only:
        yield "kept", rel / name
    for name in cmp.common_dirs:
        yield from diff_tree(left / name, right / name, rel / name)


# --- settings.json: three-way merge -----------------------------------------

def _group_key(item):
    """Hook matcher groups pair by matcher; other list items only by equality."""
    if isinstance(item, dict) and isinstance(item.get("hooks"), list):
        return item.get("matcher", "")
    return None


def _merge_list(base, core: list, project: list, path: str, conflicts, prefer_core):
    base = base if isinstance(base, list) else []

    def find(seq, key):
        return next((x for x in seq if _group_key(x) == key), _MISSING)

    out, paired = [], set()
    for item in project:
        key = _group_key(item)
        if key is not None and key not in paired:
            paired.add(key)
            c, b = find(core, key), find(base, key)
            if c is not _MISSING:
                out.append(_merge(b, c, item, f"{path}[{key or '*'}]", conflicts, prefer_core))
            elif b is _MISSING or b != item:
                out.append(item)  # the project's own group (or one it changed)
            # else: a core group the project never touched, since dropped by the core
        elif not (item in base and item not in core):
            out.append(item)  # skip only core items the core has since dropped
    for item in core:
        key = _group_key(item)
        if key is not None:
            if key in paired:
                continue
            b = find(base, key)
            if b is _MISSING or b != item:
                out.append(item)  # new or changed core group
        elif item not in project and item not in base:
            out.append(item)  # new core item; one in base was removed by the project
    return out


def _merge(base, core, project, path: str, conflicts, prefer_core):
    if isinstance(core, dict) and isinstance(project, dict):
        b = base if isinstance(base, dict) else {}
        out = {}
        for k, v in project.items():
            if k in core:
                sub = f"{path}.{k}" if path else k
                out[k] = _merge(b.get(k, _MISSING), core[k], v, sub, conflicts, prefer_core)
            elif not (k in b and b[k] == v):
                out[k] = v  # the project's own (a core key it never changed is dropped)
        for k, v in core.items():
            if k not in project and not (k in b and b[k] == v):
                out[k] = v  # new core key; an unchanged one the project deleted stays deleted
        return out
    if isinstance(core, list) and isinstance(project, list):
        return _merge_list(base, core, project, path, conflicts, prefer_core)
    if core == project:
        return project
    if base is not _MISSING:
        if project == base:
            return core  # only the core changed it
        if core == base:
            return project  # only the project changed it
    conflicts.append((path, project, core))
    return core if prefer_core else project


def merge_settings(base, core: dict, project: dict, prefer_core: bool = False):
    """Merge the new core settings into a project's; return (merged, conflicts).

    base is the core settings the previous install applied, or None when the
    target predates the baseline. conflicts lists (dotted path, project value,
    core value) for each value both sides changed differently; the project's
    value is kept unless prefer_core.
    """
    conflicts: list[tuple[str, object, object]] = []
    merged = _merge(_MISSING if base is None else base, core, project, "",
                    conflicts, prefer_core)
    return merged, conflicts


def plan_settings(target_claude: Path, prefer_core: bool = False):
    """Return (new file text, or None if unchanged; conflicts) for the target.

    Raises ValueError when the target's settings.json is not valid JSON.
    """
    raw = (target_claude / SETTINGS).read_bytes()
    try:
        project = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(str(exc)) from exc
    core = json.loads((SRC_CLAUDE / SETTINGS).read_text(encoding="utf-8"))
    base = None
    baseline = target_claude / SETTINGS_BASELINE
    if baseline.exists():
        try:
            base = json.loads(baseline.read_text(encoding="utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            base = None  # a damaged baseline only weakens the merge to a union
    merged, conflicts = merge_settings(base, core, project, prefer_core)
    if merged == project:
        return None, conflicts
    newline = "\r\n" if b"\r\n" in raw else "\n"
    text = json.dumps(merged, indent=2, ensure_ascii=False) + "\n"
    return text.replace("\n", newline), conflicts


def report_conflicts(conflicts, prefer_core: bool, preview: bool = False) -> None:
    for path, mine, theirs in conflicts:
        kept = "the core's" if prefer_core else "the project's"
        verb = "would keep" if preview else ("took" if prefer_core else "kept")
        print(f"  ⚠️  settings.json conflict at {path}: project {json.dumps(mine)}, "
              f"core {json.dumps(theirs)}; {verb} {kept}")
    if conflicts and not prefer_core:
        print("     Re-run with --prefer-core to take the core's values instead.")


def install_settings(target_claude: Path, prefer_core: bool) -> None:
    src, dest = SRC_CLAUDE / SETTINGS, target_claude / SETTINGS
    if not dest.exists():
        shutil.copy2(src, dest)
    else:
        try:
            text, conflicts = plan_settings(target_claude, prefer_core)
        except ValueError as exc:
            print(f"⚠️  {dest} is not valid JSON ({exc}); left untouched, core "
                  "settings NOT applied. Fix it and re-run.", file=sys.stderr)
            return  # keep the old baseline: nothing was applied
        if text is not None:
            dest.write_bytes(text.encode("utf-8"))
            print("✅ settings.json merged (core entries refreshed, yours kept)")
        report_conflicts(conflicts, prefer_core)
    shutil.copy2(src, target_claude / SETTINGS_BASELINE)


def do_check(target_claude: Path, prefer_core: bool = False) -> int:
    target_version = "none"
    vfile = target_claude / "VERSION"
    if vfile.exists():
        target_version = vfile.read_text(encoding="utf-8").strip()

    print(f"Core version:   source v{read_version()}  |  target v{target_version}")

    label = {
        "changed": "~ {} (overwritten)",
        "added": "+ {} (added)",
        "kept": "= {} (yours, kept)",
        "merged": "~ {} (merged: core entries refreshed, yours kept)",
        "invalid": "! {} (not valid JSON: an update leaves it untouched)",
    }
    conflicts = []
    if target_claude.is_dir():
        print("Changes an update would apply to the core (project.md/reports untouched):")
        rows = [r for r in diff_tree(SRC_CLAUDE, target_claude) if r[1] != Path(SETTINGS)]
        if (target_claude / SETTINGS).exists():
            try:
                text, conflicts = plan_settings(target_claude, prefer_core)
                if text is not None:
                    rows.append(("merged", Path(SETTINGS)))
            except ValueError:
                rows.append(("invalid", Path(SETTINGS)))
        else:
            rows.append(("added", Path(SETTINGS)))
        rows.sort(key=lambda x: str(x[1]))
    else:
        # dircmp lists both sides eagerly, so a missing target raises
        # FileNotFoundError; on a first install everything core is an addition.
        print("No .claude/ in the target yet: first install. It would add:")
        rows = [("added", Path(p.name)) for p in sorted(SRC_CLAUDE.iterdir())
                if p.name not in PRESERVED]
    if not rows:
        print("  (none — core is up to date)")
    else:
        for status, path in rows:
            print("  " + label[status].format(path.as_posix()))
    report_conflicts(conflicts, prefer_core, preview=True)
    print("Legend: ~ overwritten or merged by update   + added   = project file, left untouched")
    return 0


def do_install(target_claude: Path, prefer_core: bool = False) -> int:
    version = read_version()
    print(f"Installing AI Coding infrastructure v{version} → {target_claude.parent}")

    (target_claude / "reports").mkdir(parents=True, exist_ok=True)

    # Copy every top-level core item; skip project-owned files. copytree with
    # dirs_exist_ok merges (overwriting core files) without deleting extras.
    # settings.json is shared with the project, so it is merged, not copied.
    for item in sorted(SRC_CLAUDE.iterdir()):
        if item.name in PRESERVED or item.name == SETTINGS:
            continue
        dest = target_claude / item.name
        if item.is_dir():
            shutil.copytree(item, dest, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dest)

    # Ship only the report templates from reports/.
    for tmpl in REPORT_TEMPLATES:
        src = SRC_CLAUDE / "reports" / tmpl
        if src.exists():
            shutil.copy2(src, target_claude / "reports" / tmpl)
    print("✅ Core files copied")
    install_settings(target_claude, prefer_core)

    # Bootstrap runtime state + adapt (idempotent, non-destructive).
    subprocess.run(
        ["uv", "run", "--script", ".claude/skills/agent-coordination/scripts/bootstrap.py"],
        cwd=target_claude.parent, check=True,
    )
    print(f"Done. Installed v{version} into {target_claude}/")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install/update the toolkit core")
    parser.add_argument("--check", action="store_true", help="Preview changes; write nothing")
    parser.add_argument(
        "--prefer-core", action="store_true",
        help="Where core and project set a settings.json value differently, take "
             "the core's (default: keep the project's)",
    )
    parser.add_argument("target", help="Target project directory")
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.is_dir():
        print(f"❌ Target is not a directory: {target}", file=sys.stderr)
        return 1

    target_claude = target / ".claude"
    if args.check:
        return do_check(target_claude, args.prefer_core)
    return do_install(target_claude, args.prefer_core)


if __name__ == "__main__":
    # Windows defaults piped stdout/stderr to a legacy codepage (cp1252), which
    # makes the status glyphs above raise UnicodeEncodeError. Force UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
