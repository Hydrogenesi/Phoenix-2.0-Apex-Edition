# GitHub Actions CI/CD Setup for Cold Fold Engine

## Workflows

### 1. Build and Push (`build.yml`)
- **Trigger:** Push to `main`/`develop`, PRs, and semantic version tags (`v*`)
- **Actions:**
  - Multi-platform builds (linux/amd64, linux/arm64)
  - Automatic Docker Hub push with semantic tagging
  - Trivy vulnerability scanning
  - GitHub Advanced Security integration

### 2. Test (`test.yml`)
- **Trigger:** Push to `main`/`develop`, PRs
- **Actions:**
  - Python unit tests with pytest
  - Code coverage reporting
  - Redis service for integration tests
  - Codecov integration

### 2b. Docker Validation (`docker-validation.yml`)
- **Trigger:** Push to `main`/`develop`, PRs, manual run
- **Needs no secrets.** Builds locally with `load: true` and pushes nothing.
- **Checks (each fails the job):**
  - Dockerfile lint (hadolint, errors only)
  - Runtime image build (`--target runtime`) and test image build (`--target test`)
  - Python version and imports (`server`, `Einstein`, `cold_fold`, `cold_fold_signatures`)
  - `pip check`
  - Container starts with its own CMD and `/health` answers within 30 s
  - pytest inside the test image, as the non-root `app` user
  - Runtime user is not root
  - Trivy: no fixable CRITICAL vulnerabilities (approved exceptions go in `.trivyignore`)
- **Recorded, not gating:** `comprehensive_test_suite.py` output (it always exits 0)
- **Evidence artifact:** `docker-evidence-<run>-<attempt>` (pytest.xml, pip freeze/check,
  health.json, startup log, security-report.json, sbom.cdx.json, image-metadata.json,
  validation-summary.json), kept 90 days
- Actions are pinned to commit SHAs.

Run the same images locally:

```bash
docker build --target runtime -t cold-fold-engine .
docker build --target test -t cold-fold-engine:test .
docker run --rm cold-fold-engine:test
docker run --rm -p 5000:5000 cold-fold-engine
```

The images install `requirements.lock` and `requirements-test.lock`, which pin every
package with hashes. After changing `requirements.txt`, `requirements-test.txt` or
`requirements-governance.txt`, regenerate both with pip-tools on Python 3.12:

```bash
pip-compile --generate-hashes --allow-unsafe --strip-extras --no-emit-index-url \
  --output-file requirements.lock requirements.txt
pip-compile --generate-hashes --allow-unsafe --strip-extras --no-emit-index-url \
  --output-file requirements-test.lock requirements.txt requirements-test.txt requirements-governance.txt
```

`requirements-all.lock` adds the shape pipeline packages in `requirements-shapes.txt`
(GalSim, SciPy, Astropy). The test workflow installs it. It is built with uv, and takes
every shared version from the two lockfiles above, so regenerate it after them:

```bash
uv pip compile --python-version 3.12 --python-platform x86_64-manylinux_2_28 --generate-hashes \
  -c requirements.lock -c requirements-test.lock \
  requirements.txt requirements-test.txt requirements-governance.txt requirements-shapes.txt \
  -o requirements-all.lock
```

### 3. Deploy (`deploy.yml`)
- **Trigger:** Successful build + manual workflow_dispatch
- **Actions:**
  - Automated staging deployment
  - Manual production deployment (requires approval)
  - SSH deployment to remote servers
  - Slack notifications

## Required GitHub Secrets

Set these in **Settings → Secrets and variables → Actions**:

### Docker Hub
- `DOCKER_USERNAME`: Your Docker Hub username
- `DOCKER_PASSWORD`: Docker Hub access token (not password)

### Deployment (Optional)
- `DEPLOY_KEY`: SSH private key for deployment servers
- `STAGING_HOST`: Staging server hostname/IP
- `STAGING_USER`: Staging server SSH user
- `PROD_HOST`: Production server hostname/IP
- `PROD_USER`: Production server SSH user
- `SLACK_WEBHOOK`: Slack webhook URL for notifications

## Quick Start

1. Push to GitHub:
   ```bash
   git remote add origin https://github.com/YOUR_USER/cold-fold-framework.git
   git branch -M main
   git push -u origin main
   ```

2. Set secrets in GitHub Settings

3. Tag a release to trigger builds:
   ```bash
   git tag v1.0.0
   git push origin v1.0.0
   ```

## Image Tags Generated

For commit `abc123def` on `main` branch:
- `docker.io/USERNAME/cold-fold-engine:main`
- `docker.io/USERNAME/cold-fold-engine:main-abc123d`
- `docker.io/USERNAME/cold-fold-engine:latest` (if main branch)

For tag `v1.2.3`:
- `docker.io/USERNAME/cold-fold-engine:1.2.3`
- `docker.io/USERNAME/cold-fold-engine:1.2`
- `docker.io/USERNAME/cold-fold-engine:latest`

## Build Cache

GitHub Actions cache is automatically stored and reused across runs, speeding up subsequent builds by ~40%.

## Vulnerability Scanning

Trivy scans your image after each build and uploads results to GitHub Security tab.
