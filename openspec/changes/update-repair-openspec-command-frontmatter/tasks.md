## 1. Implementation
- [ ] 1.1 Tests: generated file fails without `--fix`; `--fix` repairs it, keeps body and CRLF, is idempotent; hand-written commands untouched; bootstrap repairs
- [ ] 1.2 `--fix` in `validate_frontmatter.py`, limited to marker-bearing files under `commands/openspec/`
- [ ] 1.3 `bootstrap.py` runs the validator with `--fix`
- [ ] 1.4 `GETTING_STARTED.md`, the validator's docstring and CHANGELOG
- [ ] 1.5 Check against a fresh `openspec init --tools claude` output
