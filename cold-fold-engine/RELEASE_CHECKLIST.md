# Release checklist

Use this before every `cold-fold-engine` release. Run all commands from the
`cold-fold-engine/` folder. The tests enforce most of it:
`tests/test_release_consistency.py` fails if any version number, digest or
generated file is out of sync.

## 1. Start clean

```bash
git checkout main && git pull
git status            # expect: nothing to commit, working tree clean
```

## 2. Bump the version everywhere it appears

Set the new version (example: `7.2.0`) in all six of these:

| File | Field |
|---|---|
| `pyproject.toml` | `version = "7.2.0"` |
| `cold_fold_engine/__init__.py` | `__version__ = "7.2.0"` |
| `ci/golden.json` | `"version": "7.2.0"` |
| `CITATION.cff` | `version: 7.2.0` and `date-released:` |
| `../CITATION.cff` (repo root, used by GitHub's **Cite this repository**) | `version: 7.2.0` |
| `CHANGELOG.md` | a new `## 7.2.0 — YYYY-MM` section at the top |

## 3. Write the release notes

Create `RELEASE_NOTES_v7.2.0.md` with:

- New features
- Fixes
- Breaking changes (say "None" if there are none)
- Documentation changes
- How to verify it (install, run the tests, and the digest from `ci/golden.json`)

## 4. Update the reference digests (only if output changed on purpose)

If a change is meant to alter runtime output, regenerate the digests and
update `ci/golden.json`:

```bash
python -c "import cold_fold_engine as cf; print(cf.CosmogenicEngine().run_to_completion()['digest'])"
python -c "import cold_fold_engine as cf; t = cf.Runtime(perturbations=cf.DEFAULT_SCENARIO).run(120); print(len(t), t.digest())"
```

Put the first value in `organism.digest`, and the step count and second value
in `runtime.steps` and `runtime.digest`. Explain the change in the release notes.

If runtime behaviour has **not** changed, leave the digests alone. A changed
digest you didn't intend is a bug, not a release.

`ci/golden.json` is the only place these values live. Don't copy them into the
README, the examples or the tests.

## 5. Regenerate the Pyto edition

```bash
python tools/build_pyto.py
```

This rebuilds `cold_fold_pyto.py` from the current package and `ci/golden.json`.

## 6. Check everything locally

```bash
pip install -e ".[test]"
python -m pytest tests -q              # expect: all tests pass
python -I ci/verify_run.py             # expect: every line "ok"
python tools/build_pyto.py --check     # expect: up to date
```

## 7. Merge through a pull request

Open a PR and wait until **all** checks are green:

- `cold-fold-engine`: tests on Linux and Windows, Python 3.10–3.14
- `cold-fold release check`: builds the wheel and tests the installed package
- `cold-fold JOSS draft PDF`: builds the paper (runs when `paper/` changes)

Then merge into `main`.

## 8. Tag and publish the GitHub release

```bash
git checkout main && git pull
git tag cold-fold-v7.2.0
git push origin cold-fold-v7.2.0
```

The tag runs the release check again. It fails if the tag doesn't match the
package version (for example `cold-fold-v7.2.1` on a 7.2.0 build). Then on
GitHub go to **Releases → Draft a new release**, choose the tag, and paste in
`RELEASE_NOTES_v7.2.0.md`.

## 9. Archive on Zenodo

Archive the **exact commit the release check tested**, not the tag name and not
whatever `main` holds now. Tags can be moved, so resolve the tag once, compare
it with the commit the tag-triggered release check validated, and archive that
commit SHA.

1. Open the `cold-fold release check` run for the tag on GitHub (**Actions**,
   filtered to the tag). Its summary shows **Validated commit**. Or, with the
   GitHub CLI:

   ```bash
   gh run list --workflow cold-fold-release.yml --branch cold-fold-v7.2.0 \
     --json headSha,conclusion --jq '.[0]'
   ```

   The conclusion must be `success`.

2. Check the tag still points at that commit, then archive the SHA:

   ```bash
   RELEASE_SHA=<validated commit SHA from step 1>
   git fetch origin tag cold-fold-v7.2.0
   [ "$(git rev-parse cold-fold-v7.2.0^{commit})" = "$RELEASE_SHA" ] \
     || { echo "tag has moved since it was validated: stop"; exit 1; }
   git archive --format=zip --prefix=cold-fold-engine-v7.2.0/ \
     -o cold-fold-engine-v7.2.0.zip "$RELEASE_SHA:cold-fold-engine"
   ```

   The `cold-fold-dist` artifact of that run also holds `manifest.json`, the
   SHA-256 and size of each built file, if you want to attach it to the release.

3. Upload the zip as a **New version** of the existing Zenodo record, so every
   version stays under one main DOI. Fill in the version, paste the release
   notes, and put the commit SHA in the description. A Zenodo record can't be
   deleted after publishing, so do this last.
