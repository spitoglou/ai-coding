# Change: Replace the TBD Purpose sections of the specs with real ones

## Why
`openspec archive` creates a new capability's `spec.md` with the placeholder Purpose
"TBD - created by archiving change <id>. Update Purpose after archive." Nobody updated
it for `project-adaptation` (REQ-AIC-007, found under REQ-AIC-004), and this sprint's
archives left the same placeholder in `core-installation`, `definition-validation` and
`development-tooling`. A reader of `openspec/specs/` cannot tell from the Purpose what a
capability covers or where its edges are.

## What Changes
- Write a real Purpose for each of the four specs: what the capability is for, which
  scripts own it, and what it deliberately does not cover.
- No requirement changes. A Purpose is not a requirement, so OpenSpec has no delta form
  for it: this change carries no spec delta, edits the Purpose sections directly, and is
  archived with `--skip-specs`, as `openspec/AGENTS.md` prescribes for doc-only changes.
  `openspec validate --strict` on the specs confirms the result.

## Impact
- Affected specs: `project-adaptation`, `core-installation`, `definition-validation`,
  `development-tooling` (Purpose sections only)
- Affected code: none
