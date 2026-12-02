# Change: /adapt warns that the profile import must be bare, and verifies it loads

## Why
`/adapt` step 5 tells the session to point `CLAUDE.md` at `@.claude/project.md` without
saying how the import must be written. Claude Code does not follow an `@path` import
inside a code span or a code block, so an import written as `` `@.claude/project.md` ``
is inert and the project profile silently never reaches a session. That is what happened
on the first attempt in surginurse-ai; only a fresh-session acceptance check caught it
(REQ-AIC-013, from REQ-SNAI-005).

**Cause:** the step names the import in backticks itself, which is the natural thing to
copy, and nothing after it checks the result.

## What Changes
- `/adapt` step 5 states that the import must be bare: never in backticks, never in a
  code block, and shows the line to add outside any code formatting.
- `/adapt` gains a final verification step that runs `adapt.py --check-import`.
- `adapt.py --check-import` reads `CLAUDE.md`, ignores code blocks and code spans, and
  exits 0 only when a live `@.claude/project.md` import remains. Otherwise it exits 1 and
  says why: no `CLAUDE.md`, no import, or an import that sits in backticks or a code
  block. It writes nothing.

## Impact
- Affected specs: `project-adaptation`
- Affected code: `.claude/commands/adapt.md`,
  `.claude/skills/agent-coordination/scripts/adapt.py`, `tests/test_adapt.py`
