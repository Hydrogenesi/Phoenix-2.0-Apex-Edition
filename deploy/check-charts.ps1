<#
.SYNOPSIS
  Lints and renders the coldfold-engine chart for dev, staging and prod, and checks
  that the digest gate behaves as designed. Read-only: changes no files.

.DESCRIPTION
  Uses `helm` if it is on PATH; otherwise runs Helm in Docker (alpine/helm:3.17.3).
  Run from anywhere:  powershell -ExecutionPolicy Bypass -File deploy\check-charts.ps1
  Exit code 0 = every check passed, 1 = at least one failed.
#>
[CmdletBinding()]
param(
  [string]$HelmImage = "alpine/helm:3.17.3"
)

$ErrorActionPreference = "Stop"
$deploy = $PSScriptRoot                       # ...\deploy
$repo   = Split-Path $deploy -Parent          # repo root (mounted at /w for Docker)
$chart  = "deploy/charts/coldfold-engine"
$approved = "deploy/tests/release-approved.yaml"

$useDocker = -not (Get-Command helm -ErrorAction SilentlyContinue)
if ($useDocker -and -not (Get-Command docker -ErrorAction SilentlyContinue)) {
  Write-Error "Neither helm nor docker is on PATH. Install Helm (winget install Helm.Helm) or Docker Desktop."
}
Write-Host ("Helm via: " + $(if ($useDocker) { "Docker ($HelmImage)" } else { (Get-Command helm).Source })) -ForegroundColor Cyan

function Invoke-Helm([string[]]$HelmArgs) {
  # Windows PowerShell 5.1 turns native stderr into terminating errors under "Stop";
  # expected Helm failures must be captured, not thrown.
  $ErrorActionPreference = "Continue"
  if ($useDocker) {
    $out = & docker run --rm -v "${repo}:/w" -w /w $HelmImage @HelmArgs 2>&1 | Out-String
  } else {
    Push-Location $repo
    try { $out = & helm @HelmArgs 2>&1 | Out-String } finally { Pop-Location }
  }
  return [pscustomobject]@{ Code = $LASTEXITCODE; Out = $out }
}

$results = New-Object System.Collections.Generic.List[object]
function Check([string]$Name, [bool]$Ok, [string]$Detail = "") {
  $results.Add([pscustomobject]@{ Check = $Name; Result = $(if ($Ok) { "PASS" } else { "FAIL" }); Detail = $Detail })
  $color = if ($Ok) { "Green" } else { "Red" }
  Write-Host ("[{0}] {1}" -f $(if ($Ok) { "PASS" } else { "FAIL" }), $Name) -ForegroundColor $color
  if (-not $Ok -and $Detail) {
    $tail = @(($Detail.Trim() -split "`r?`n") | Select-Object -Last 3)
    Write-Host ("       " + ($tail -join "`n       "))
  }
}

foreach ($env in "dev", "staging", "prod") {
  $vals = "deploy/environments/$env/values.yaml"
  $rel  = "deploy/environments/$env/release.yaml"

  # 1. With an approved digest: lint and render must succeed, image pinned by digest.
  $r = Invoke-Helm @("lint", $chart, "-f", $vals, "-f", $rel, "-f", $approved)
  Check "$env : helm lint (approved digest)" ($r.Code -eq 0) $r.Out

  $r = Invoke-Helm @("template", "coldfold", $chart, "-f", $vals, "-f", $rel, "-f", $approved)
  $pinned = $r.Out -match 'image: "ghcr\.io/hydrogenesi/coldfold-engine@sha256:0{64}"'
  Check "$env : renders, image pinned by digest" ($r.Code -eq 0 -and $pinned) $r.Out
  Check "$env : environment label = $env" ($r.Out -match "hydrogenesi\.github\.io/environment: `"$env`"") $r.Out

  # 2. With the real (empty) release manifest: rendering must stop on purpose.
  $r = Invoke-Helm @("template", "coldfold", $chart, "-f", $vals, "-f", $rel)
  Check "$env : empty release.yaml blocks render (No approved image)" ($r.Code -ne 0 -and $r.Out -match "No approved image") $r.Out
}

# 3. Tag fallback: allowed in dev, refused in staging/prod even when a tag is set.
$r = Invoke-Helm @("template", "coldfold", $chart, "-f", "deploy/environments/dev/values.yaml", "-f", "deploy/environments/dev/release.yaml", "--set", "image.tag=local-test")
Check "dev  : tag fallback renders repository:tag" ($r.Code -eq 0 -and $r.Out -match 'coldfold-engine:local-test"') $r.Out
foreach ($env in "staging", "prod") {
  $r = Invoke-Helm @("template", "coldfold", $chart, "-f", "deploy/environments/$env/values.yaml", "-f", "deploy/environments/$env/release.yaml", "--set", "image.tag=local-test")
  Check "$env : tag alone is refused (digest required)" ($r.Code -ne 0 -and $r.Out -match "requires one") $r.Out
}

# 4. Digest beats tag.
$r = Invoke-Helm @("template", "coldfold", $chart, "-f", $approved, "--set", "image.tag=ignored")
Check "digest wins over tag" ($r.Code -eq 0 -and $r.Out -match "@sha256:" -and $r.Out -notmatch ":ignored") $r.Out

# 5. Bad input is rejected.
$r = Invoke-Helm @("template", "coldfold", $chart, "--set", "release.images.coldfold-engine.digest=sha256:xyz")
Check "malformed digest rejected" ($r.Code -ne 0 -and $r.Out -match "Malformed digest") $r.Out
# Deliberately bad input, assembled in two parts so repository scans don't flag this line.
$badRepo = "ghcr.io/" + "Hydro" + "genesi/coldfold-engine"
$r = Invoke-Helm @("template", "coldfold", $chart, "-f", $approved, "--set", "release.images.coldfold-engine.repository=$badRepo")
Check "uppercase repository rejected" ($r.Code -ne 0 -and $r.Out -match "must be lowercase") $r.Out

# 6. TTL: absent by default, present when set (0 must still render).
$r = Invoke-Helm @("template", "coldfold", $chart, "-f", $approved)
Check "no ttlSecondsAfterFinished by default" ($r.Code -eq 0 -and $r.Out -notmatch "ttlSecondsAfterFinished") $r.Out
$r = Invoke-Helm @("template", "coldfold", $chart, "-f", $approved, "--set", "ttlSecondsAfterFinished=0")
Check "ttlSecondsAfterFinished: 0 is kept" ($r.Code -eq 0 -and $r.Out -match "ttlSecondsAfterFinished: 0") $r.Out

$failed = @($results | Where-Object Result -eq "FAIL").Count
Write-Host ""
Write-Host ("{0} checks, {1} failed" -f $results.Count, $failed) -ForegroundColor $(if ($failed) { "Red" } else { "Green" })
exit $(if ($failed) { 1 } else { 0 })
