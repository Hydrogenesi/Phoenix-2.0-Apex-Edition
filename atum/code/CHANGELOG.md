# Changelog

## [0.1.0-pre] — Pre-Release Candidate

### Added
- Initial Apex CLI with full Atlas/Codex pipeline
- Multi-format artifact generation (HTML, JSON, PNG, PDF)
- Release bundler with manifest and versioned output (`apex atlas-bundle`, `apex atlas-release`)
- `triad.toml` configuration system:
  - `output_dir`
  - `clean_runs`
  - `verbose`
  - `bundle_dir`
  - `include_pdf`
  - `include_html`
  - `include_codex`
- Git-independent fallback for commit hash resolution (`"unknown"` outside a repo)
- Full wheel and sdist build support (`apex atlas-bundle`, `python3 -m build`)
- CI-ready GitHub Actions workflow (build-only, no secrets required)
- Full CLI command suite: `atlas-build`, `atlas-bundle`, `atlas-release`, `atlas-clean`, `atlas-verify`
- Nested release layout (`release/v*/`, from `apex_codex_release.py`) and flat CLI layout (`release_v*/`, from `apex/commands/atlas_release.py`) — kept as two independent implementations

### Changed
- Updated `.gitignore` to support both release directory patterns
- README updated to reflect the live configuration surface and release behavior

### Verified
- Wheel installability in isolated environments
- Sdist build + installability in isolated environments
- Full pipeline execution from a genuinely fresh clone (~27–28s)
- Artifact verification before and after build
- Correct behavior of all `triad.toml` configuration knobs
- Clean repo state after full build and cleanup

### Notes
This is a **pre-release**.
No PyPI publish step.
No GA commitment.
Tag must be created manually using operator credentials (tag pushes are not permitted from this session's scoped git credentials).
