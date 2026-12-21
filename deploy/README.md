# Deployment: Cold Fold engine

Helm chart and per-environment settings for running the Cold Fold plate-pipeline
engine (`cold-fold-engine/`) on Kubernetes as a scheduled batch job.

**Status (2026-12-06): drafted, not yet validated by Helm.** Run
`deploy\check-charts.ps1` on a machine with Helm or Docker to lint and render it.
Nothing here has been deployed, and no container image exists yet.

```
deploy/
├── charts/coldfold-engine/      Helm chart: one CronJob + ServiceAccount
├── environments/
│   ├── dev/      values.yaml    schedule, limits, gating for dev
│   │             release.yaml   the exact image approved for dev (digest)
│   ├── staging/  ...
│   └── prod/     ...
├── tests/release-approved.yaml  dummy approved digest, for chart checks only
└── check-charts.ps1             lint + render + gate checks (read-only)
```

## How an image gets approved

Images are pinned **by digest**, never by a moving tag. Each environment's
`release.yaml` names the digest that may run there:

```yaml
release:
  environment: prod
  sourceCommit: "<40-char commit>"
  images:
    coldfold-engine:
      repository: ghcr.io/hydrogenesi/coldfold-engine
      digest: "sha256:<64 hex>"
```

The chart resolves the image in this order:

1. `digest` in `release.yaml` → `repository@sha256:…` (always wins)
2. `image.tag` → `repository:tag`, **only** where `image.requireDigest` is false (dev)
3. otherwise rendering **fails**: *"No approved image for coldfold-engine …"*

All three `release.yaml` files start with an empty digest, so nothing can deploy
until an image is built and approved. That failure is intended.

## Rendering by hand

```powershell
helm template coldfold deploy/charts/coldfold-engine `
  -f deploy/environments/prod/values.yaml `
  -f deploy/environments/prod/release.yaml
```

Always pass both files, values first, release second.

## Environments

| | dev | staging | prod |
|---|---|---|---|
| Schedule | every 6 h | 05:00 PT daily | 06:00 PT daily |
| Digest required | no (tag fallback for testing) | yes | yes |
| Finished Jobs kept | 1 day | 3 days | history limits only (5) |
| Retries / time limit | 1 / 30 min | 1 / 60 min | 2 / 2 h |

## Not built yet (planned, in order)

These were part of the earlier deployment plan and slot in without changing the chart:

1. **Container image** — a `Dockerfile` for `cold-fold-engine/` (non-root UID 10001,
   working dir `/app`, writable `/runs` and `/tmp`, matching the chart's defaults).
2. **Build workflow** — build, Trivy scan, push to `ghcr.io/hydrogenesi/coldfold-engine`,
   write the digest and commit into `environments/dev/release.yaml`.
3. **Signing** — Cosign keyless signing of the **digest**, verified with
   `--certificate-identity` and `--certificate-oidc-issuer`; SBOM attached.
4. **Promotion** — a pull request that copies dev's entry into staging (then staging
   into prod), so every promotion is reviewed. `release.yaml` is the only file it touches.
5. **Argo CD** — one Application per environment, each reading `values.yaml` + `release.yaml`.
6. **Web/UI service** — if one is added later, give it its own chart with a Deployment,
   Service, Ingress (host placeholder `phoenix.example.com` until a domain is registered)
   and a PodDisruptionBudget; it gets its own entry under `release.images`.
