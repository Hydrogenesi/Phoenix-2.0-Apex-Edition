"""Release metadata stays in sync with ci/golden.json, the single source of truth.

These checks need the source checkout. When the tests run against an installed
wheel from a copied tests/ folder, the files are absent and the checks skip.
"""
import json
import re
from pathlib import Path

import pytest

import cold_fold_engine as cf

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "ci" / "golden.json"

needs_checkout = pytest.mark.skipif(not GOLDEN.exists(), reason="source checkout files not present")


def _golden():
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


@needs_checkout
def test_package_version_matches_golden():
    assert cf.__version__ == _golden()["version"]


@needs_checkout
def test_pyproject_version_matches_golden():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'^version\s*=\s*"([^"]+)"', text, re.M).group(1) == _golden()["version"]


@needs_checkout
def test_changelog_has_entry_for_version():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(rf"^##\s+{re.escape(_golden()['version'])}\b", text, re.M)


@needs_checkout
def test_pyto_edition_digest_matches_golden():
    text = (ROOT / "cold_fold_pyto.py").read_text(encoding="utf-8")
    assert re.search(r'EXPECTED_DIGEST = "([0-9a-f]{64})"', text).group(1) == _golden()["runtime"]["digest"]


@needs_checkout
def test_golden_digests_reproduce():
    g = _golden()
    assert cf.CosmogenicEngine().run_to_completion()["digest"] == g["organism"]["digest"]
    trace = cf.Runtime(perturbations=cf.DEFAULT_SCENARIO).run(g["runtime"]["max_steps"])
    assert trace.digest() == g["runtime"]["digest"]


@needs_checkout
def test_citation_version_matches_golden():
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert re.search(r"^version:\s*(\S+)", text, re.M).group(1) == _golden()["version"]


@needs_checkout
def test_release_notes_exist_for_version():
    assert (ROOT / f"RELEASE_NOTES_v{_golden()['version']}.md").exists()


@needs_checkout
def test_pyto_edition_is_up_to_date():
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_pyto", ROOT / "tools" / "build_pyto.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert (ROOT / "cold_fold_pyto.py").read_text(encoding="utf-8") == mod.render(), (
        "cold_fold_pyto.py is stale; run: python tools/build_pyto.py"
    )


@needs_checkout
def test_checklist_tag_matches_release_workflow_trigger():
    workflow = ROOT.parent / ".github" / "workflows" / "cold-fold-release.yml"
    if not workflow.exists():
        pytest.skip("release workflow not present")
    patterns = re.findall(r'tags:\s*\[\s*"([^"]+)\*"', workflow.read_text(encoding="utf-8"))
    assert patterns, "no tag trigger found in cold-fold-release.yml"
    tags = re.findall(r"git tag (\S+)", (ROOT / "RELEASE_CHECKLIST.md").read_text(encoding="utf-8"))
    assert tags, "no `git tag` line in RELEASE_CHECKLIST.md"
    for tag in tags:
        assert any(tag.startswith(p) for p in patterns), f"{tag} would not trigger {patterns}"


@needs_checkout
def test_repo_root_citation_version_matches_golden():
    root_cff = ROOT.parent / "CITATION.cff"
    if not root_cff.exists():
        pytest.skip("not inside the Phoenix repository")
    text = root_cff.read_text(encoding="utf-8")
    assert re.search(r"^version:\s*(\S+)", text, re.M).group(1) == _golden()["version"]
