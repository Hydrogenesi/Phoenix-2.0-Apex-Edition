# Contributing to Apex / ATUM_ATOM_Triad

## Overview
This project follows a controlled scientific release flow:
pre-release → feedback → refinement → GA.

## Pre-Release Phase (0.1.0rc1)
The current version is a release candidate.
All core functionality is validated:
- wheel/sdist installability
- full Atlas/Codex pipeline
- multi-format artifacts
- git-independent operation

## How to Contribute

### 1. Install the Release Candidate
Use the wheel or sdist from the release bundle (`code/release/`), or install from source:
```
cd code
pip install -e .
```

### 2. Run the Pipeline
All `apex` commands are run from the `code/` directory:
```
cd code
apex atlas-build
apex atlas-verify
apex atlas-bundle
```

### 3. Submit Feedback
Use the "Pre-Release Feedback" issue template.

### 4. Report Bugs
Use the "Bug Report" issue template.

## Code Contributions
Pull requests should:
- Target the `main` branch
- Include tests where applicable
- Maintain release hygiene (no stray artifacts — see `.gitignore` at the repo root for what's generated vs. tracked)

## Release Discipline
GA is intentionally withheld until feedback is incorporated.
PyPI publish step remains disabled.
