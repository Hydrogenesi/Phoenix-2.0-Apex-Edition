# Multi-stage build for production optimization
#
# Stages:
#   builder  installs requirements.lock (hash-locked requirements.txt) into a virtual environment
#   base     the app on python:3.12-slim, run by a non-root user
#   test     base + requirements-test.lock (adds test and governance requirements), runs pytest
#
# The .lock files are generated from the .txt files with pip-tools; see GITHUB_ACTIONS.md.
#   runtime  base + health check, runs server.py (last stage, so the default target)
FROM python:3.12-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH

WORKDIR /build

COPY requirements.lock .

RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r requirements.lock

# Shared base for the test and runtime images
FROM python:3.12-slim AS base

ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN groupadd --system app \
    && useradd --system --gid app --create-home --home-dir /home/app app

WORKDIR /engine

# Python dependencies from the builder
COPY --from=builder /opt/venv /opt/venv

# Application code (owned by root, read-only for the app user)
COPY . .

# Test image: adds the test and governance requirements, then runs pytest as the app user
FROM base AS test

RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r requirements-test.lock

USER app

CMD ["python", "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider"]

# Final stage
FROM base AS runtime

USER app

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:5000/health', timeout=5).read()"]

CMD ["python", "server.py"]
