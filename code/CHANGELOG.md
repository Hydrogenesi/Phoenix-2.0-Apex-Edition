# Changelog

## 0.1.0rc1 — Release Candidate 1
### Added
- Full Atlas/Codex pipeline (10 artifacts)
- Release bundler with multi-format outputs (PDF, HTML, Codex)
- Git-independent commit hash fallback ("unknown")
- Complete CLI command suite:
  - apex atlas-build
  - apex atlas-bundle
  - apex atlas-release
  - apex atlas-clean
  - apex atlas-verify
- `triad.toml` config (output_dir, clean_runs, verbose, bundle_dir, include_pdf/html/codex)

### Validated
- Wheel installability in isolated venv
- Sdist build + installability in isolated venv
- Full pipeline execution from fresh install (~27s)
- atlas-verify correctness (missing → valid)
- Repo hygiene (.gitignore discipline, no untracked files)
- GitHub Actions release workflow (build-only; publish intentionally withheld)

### Withheld
- PyPI publish step
- GA version tag

### Notes
This release candidate marks the transition from internal validation to controlled external feedback.
