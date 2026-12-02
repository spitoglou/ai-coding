# Change: The kit repairs the frontmatter of OpenSpec's generated commands

## Why
`openspec init --tools claude` (checked against OpenSpec 0.20.0) writes
`.claude/commands/openspec/{apply,archive,proposal}.md` with this frontmatter:

```yaml
name: OpenSpec: Apply
description: Implement an approved OpenSpec change and keep tasks in sync.
category: OpenSpec
tags: [openspec, apply]
```

The unquoted `name: OpenSpec: Apply` is not valid YAML, so the block fails to parse and
the command loads without its description. Quoting it only exposes the next problem:
`name`, `category` and `tags` are not command keys Claude Code supports, so
`validate_frontmatter.py` reports nine errors. edu_streamlit, handwrite and surginurse-ai
each fixed the files by hand (REQ-AIC-010, superseding REQ-SNAI-004 and REQ-AIC-012).

**Cause:** the files come from an external generator whose frontmatter targets more than
one tool; nothing in the kit adjusts them, and the validator only reports.

## What Changes
- `validate_frontmatter.py --fix` repairs OpenSpec-generated commands before validating:
  in files under `.claude/commands/openspec/` that carry the `<!-- OPENSPEC:START -->`
  marker it removes the `name`, `category` and `tags` lines from the frontmatter, keeping
  `description`, the body and the file's newline style. Other files are never modified;
  their problems are still reported.
- `bootstrap.py` runs the validator with `--fix`, so the repair happens on install and at
  every session start, including after a later `openspec init` or `openspec update`.
- `GETTING_STARTED.md` explains what is repaired and why.

## Impact
- Affected specs: `definition-validation` (new capability)
- Affected code: `.claude/skills/agent-coordination/scripts/validate_frontmatter.py`,
  `.claude/skills/agent-coordination/scripts/bootstrap.py`,
  `tests/test_validate_frontmatter.py`
- Repositories with the generated files get them rewritten once, at the next session
  start after updating the kit. Ones already cut down by hand are left unchanged.
