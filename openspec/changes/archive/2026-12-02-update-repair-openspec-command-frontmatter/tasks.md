## 1. Implementation
- [x] 1.1 Tests: generated file fails without `--fix`; `--fix` repairs it, keeps body and CRLF, is idempotent; hand-written commands untouched; bootstrap repairs
- [x] 1.2 `--fix` in `validate_frontmatter.py`, limited to marker-bearing files under `commands/openspec/`
- [x] 1.3 `bootstrap.py` runs the validator with `--fix`
- [x] 1.4 `GETTING_STARTED.md`, the validator's docstring and CHANGELOG
- [x] 1.5 Check against a fresh `openspec init --tools claude` output
