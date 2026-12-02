#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///
"""Adapt the toolkit's generic core to this project (deterministic pass).

Cross-platform replacement for adapt.sh. Seeds .claude/project.md from the
template if missing, then regenerates ONLY the <!-- CORE:AUTODETECT --> block
with the project's detected toolchain. Everything outside that block (your
"Project-specific notes") is preserved.

Idempotent and rerunnable: project.md is written only when a detected value
changes, in the file's own newline style, so a session start on an unchanged
project leaves it untouched. The richer, judgement-based adaptation is done by
the `/adapt` command.

--check-import verifies instead: it exits 0 only if CLAUDE.md imports
@.claude/project.md where Claude Code will follow it, i.e. outside every code
span and code block, and writes nothing. An import in backticks is inert and
the profile silently never loads.

Usage: run from the project root
    uv run --script adapt.py
    uv run --script adapt.py --check-import
"""

import argparse
import re
import sys
import tomllib
from datetime import date as date_cls
from pathlib import Path

START = "<!-- CORE:AUTODETECT:START -->"
END = "<!-- CORE:AUTODETECT:END -->"

UNKNOWN_CMD = "(configure in Toolchain overrides)"

DATE_RE = re.compile(r"_Auto-detected (\d{4}-\d{2}-\d{2})\.")


# Recognised Python type checkers, in precedence order when more than one is
# declared. basedpyright is a pyright fork that also reads [tool.pyright], so it
# ranks first; mypy is no longer assumed when nothing is declared.
PY_TYPECHECKERS = {
    "basedpyright": "uv run basedpyright",
    "pyright": "uv run pyright",
    "mypy": "uv run mypy .",
}


def _dep_name(spec) -> str | None:
    """Normalised distribution name from a PEP 508 string, or None."""
    if not isinstance(spec, str):  # e.g. {include-group = "..."} in dependency-groups
        return None
    m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", spec)
    return re.sub(r"[-_.]+", "-", m.group(1)).lower() if m else None


def python_typecheck(pyproject: Path) -> str:
    """Type-check command for the checker pyproject.toml declares, else UNKNOWN_CMD.

    A checker listed as a development dependency outranks one that only has a
    [tool.<checker>] section; within each, PY_TYPECHECKERS order decides.
    """
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return UNKNOWN_CMD

    tool = data.get("tool", {})
    poetry = tool.get("poetry", {})
    specs: list = list(tool.get("uv", {}).get("dev-dependencies", []))
    for group in data.get("dependency-groups", {}).values():
        specs.extend(group)
    for extra in data.get("project", {}).get("optional-dependencies", {}).values():
        specs.extend(extra)
    names = {_dep_name(s) for s in specs}
    names |= {_dep_name(k) for k in poetry.get("dev-dependencies", {})}
    for group in poetry.get("group", {}).values():
        names |= {_dep_name(k) for k in group.get("dependencies", {})}

    for evidence in (names, set(tool)):
        for checker, command in PY_TYPECHECKERS.items():
            if checker in evidence:
                return command
    return UNKNOWN_CMD


def detect_toolchain(root: Path) -> dict:
    """Return toolchain facts detected from config files in root."""
    name = root.resolve().name

    def field(path: Path, pattern: str) -> str | None:
        try:
            m = re.search(pattern, path.read_text(encoding="utf-8"), re.MULTILINE)
            return m.group(1) if m else None
        except OSError:
            return None

    if (root / "pyproject.toml").exists():
        info = dict(type="Python", pm="uv", test="uv run pytest",
                    lint="uv run ruff check .", typecheck=python_typecheck(root / "pyproject.toml"),
                    build="uv build")
        info["name"] = field(root / "pyproject.toml", r'^name = "(.*)"') or name
    elif (root / "package.json").exists():
        info = dict(type="Node.js", pm="npm", test="npm test",
                    lint="npm run lint", typecheck="npm run typecheck", build="npm run build")
        info["name"] = field(root / "package.json", r'"name"\s*:\s*"([^"]*)"') or name
    elif (root / "Cargo.toml").exists():
        info = dict(type="Rust", pm="cargo", test="cargo test",
                    lint="cargo clippy", typecheck="cargo check", build="cargo build --release")
        info["name"] = field(root / "Cargo.toml", r'^name = "(.*)"') or name
    elif (root / "go.mod").exists():
        module = field(root / "go.mod", r"^module (.*)")
        info = dict(type="Go", pm="go", test="go test ./...",
                    lint="golangci-lint run", typecheck="go vet ./...", build="go build ./...")
        info["name"] = module.split("/")[-1] if module else name
    else:
        info = dict(type="Unknown", pm="n/a", test=UNKNOWN_CMD,
                    lint=UNKNOWN_CMD, typecheck=UNKNOWN_CMD, build=UNKNOWN_CMD, name=name)
    return info


def build_block(info: dict, today: str) -> str:
    """Render the managed AUTODETECT block body (between the markers)."""
    return (
        f"**Project:** {info['name']}\n"
        f"**Type:** {info['type']}\n"
        f"**Package manager:** {info['pm']}\n\n"
        "| Task | Command |\n"
        "|------|---------|\n"
        f"| Test | `{info['test']}` |\n"
        f"| Lint | `{info['lint']}` |\n"
        f"| Type check | `{info['typecheck']}` |\n"
        f"| Build | `{info['build']}` |\n\n"
        f'_Auto-detected {today}. Override any wrong value under "Toolchain overrides" below._\n'
    )


def current_block(text: str) -> str:
    """Return the content between START/END markers, newlines normalised to LF."""
    start_i = text.index(START) + len(START)
    return text[start_i:text.index(END)].replace("\r\n", "\n")


def splice_block(text: str, block: str, newline: str = "\n") -> str:
    """Replace the content between START/END markers with `block`."""
    start_i = text.index(START) + len(START)
    end_i = text.index(END)
    return text[:start_i] + ("\n" + block).replace("\n", newline) + text[end_i:]


PROFILE_IMPORT = "@.claude/project.md"
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CODE_SPAN_RE = re.compile(r"(`+)(.+?)\1")
LIVE_IMPORT_RE = re.compile(r"(?<![\w@`/])@\.claude/project\.md(?![\w-])")


def check_import(claude_md: Path) -> tuple[bool, str]:
    """Return (ok, message): does CLAUDE.md import the profile where it loads?

    Claude Code does not follow an @path import inside a code span or a code
    block, so those mentions are reported rather than counted.
    """
    bare = f"Add this line to CLAUDE.md, bare (no backticks, no code block):\n   {PROFILE_IMPORT}"
    if not claude_md.exists():
        return False, f"❌ No CLAUDE.md here, so nothing imports the profile. {bare}"
    fence = None
    live = in_block = in_span = False
    for line in claude_md.read_text(encoding="utf-8").splitlines():
        m = FENCE_RE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            elif PROFILE_IMPORT in line:
                in_block = True
            continue
        if m:
            fence = m.group(1)
            continue
        outside_code = CODE_SPAN_RE.sub("", line)
        if PROFILE_IMPORT in line and PROFILE_IMPORT not in outside_code:
            in_span = True
        if LIVE_IMPORT_RE.search(outside_code):
            live = True
    if live:
        return True, f"✅ CLAUDE.md imports {PROFILE_IMPORT}: the profile loads in every session"
    where = " and ".join(
        w for w, hit in (("backticks", in_span), ("a code block", in_block)) if hit
    )
    if where:
        return False, (f"❌ CLAUDE.md mentions {PROFILE_IMPORT} only inside {where}, which "
                       f"Claude Code does not import: the profile never loads. {bare}")
    return False, f"❌ CLAUDE.md has no {PROFILE_IMPORT} import. {bare}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Adapt the toolkit core to this project")
    parser.add_argument(
        "--check-import", action="store_true",
        help="Only verify that CLAUDE.md imports .claude/project.md live; write nothing",
    )
    args = parser.parse_args(argv)
    if args.check_import:
        ok, message = check_import(Path("CLAUDE.md"))
        print(message)
        return 0 if ok else 1

    claude_dir = Path(".claude")
    project_md = claude_dir / "project.md"
    template = claude_dir / "project-template.md"

    if not claude_dir.is_dir():
        print("❌ No .claude/ directory here. Run from the project root.", file=sys.stderr)
        return 1

    if not project_md.exists():
        if not template.exists():
            print(f"❌ Template missing: {template}", file=sys.stderr)
            return 1
        project_md.write_bytes(template.read_bytes())  # keep the template's newlines
        print(f"✅ Created {project_md} from template")

    text = project_md.read_text(encoding="utf-8", newline="")  # no newline translation
    if START not in text or END not in text:
        print(f"❌ {project_md} is missing the CORE:AUTODETECT markers.", file=sys.stderr)
        print(f"   Restore them from {template} (or delete project.md to reseed).", file=sys.stderr)
        return 1

    info = detect_toolchain(Path("."))

    # Render with the date already recorded: if that matches, nothing detected
    # has changed and the date must not move on its own. Writing anyway left
    # every repository with a one-line diff on each new day.
    existing = current_block(text)
    recorded = DATE_RE.search(existing)
    if recorded and "\n" + build_block(info, recorded.group(1)) == existing:
        print(f"✅ Adapted core to: {info['name']} ({info['type']}) — AUTODETECT block already current")
        return 0

    newline = "\r\n" if "\r\n" in text else "\n"
    block = build_block(info, date_cls.today().isoformat())
    project_md.write_text(splice_block(text, block, newline), encoding="utf-8", newline="")

    print(f"✅ Adapted core to: {info['name']} ({info['type']}) — refreshed AUTODETECT block in {project_md}")
    return 0


if __name__ == "__main__":
    # Windows defaults piped stdout/stderr to a legacy codepage (cp1252), which
    # makes the status glyphs above raise UnicodeEncodeError. Force UTF-8.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
