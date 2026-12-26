# Signs SHA256SUMS.txt with your private GPG key. GPG asks for the passphrase itself;
# this script never sees it. Only the public key is exported.
param(
    [Parameter(Mandatory)][string]$Fingerprint,
    [string]$EvidenceDir = (Split-Path $PSScriptRoot -Parent),
    [string]$SignatureDir,
    [string]$Gpg
)
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "gpg-common.ps1")

$evidence = Get-FullPath $EvidenceDir
if (-not $SignatureDir) { $SignatureDir = "$evidence-signature" }
$signatures = Get-FullPath $SignatureDir
$separator = [System.IO.Path]::DirectorySeparatorChar
if ("$signatures$separator".StartsWith("$evidence$separator", [StringComparison]::OrdinalIgnoreCase)) {
    throw "SIGN FAIL: Keep the signature outside the evidence folder."
}
$key = Get-Fingerprint $Fingerprint
$gpgPath = Find-Gpg $Gpg
$manifest = Join-Path $evidence "SHA256SUMS.txt"
$signature = Join-Path $signatures "SHA256SUMS.txt.asc"
$publicKey = Join-Path $signatures "signing-key.pub.asc"
$record = Join-Path $signatures "release-record.json"
foreach ($file in $signature, $publicKey, $record) {
    if (Test-Path -LiteralPath $file) { throw "SIGN FAIL: $file already exists. Move it away first." }
}

# Sign only evidence that is intact and committed.
Push-Location -LiteralPath $evidence
try {
    & (Join-Path $PSScriptRoot "verify-sha256sums.ps1")
    $changes = git status --porcelain --untracked-files=all -- .
    if ($LASTEXITCODE -ne 0) { throw "SIGN FAIL: The evidence folder is not in a Git repository." }
    if ($changes) { throw "SIGN FAIL: Commit the evidence folder first." }
    $commit = git rev-parse HEAD
    $branch = git branch --show-current
    $url = (git remote get-url origin) -replace '^(https?://)[^/@]*@', '$1'
}
finally { Pop-Location }

New-Item -ItemType Directory -Force -Path $signatures | Out-Null
& $gpgPath --armor --local-user "$key!" --digest-algo SHA512 --output (ConvertTo-GpgPath $gpgPath $signature) `
    --detach-sign (ConvertTo-GpgPath $gpgPath $manifest)
if ($LASTEXITCODE -ne 0) { throw "SIGN FAIL: GPG could not sign (exit code $LASTEXITCODE)." }
& $gpgPath --armor --export-options export-minimal --output (ConvertTo-GpgPath $gpgPath $publicKey) --export $key
if ($LASTEXITCODE -ne 0) { throw "SIGN FAIL: GPG could not export the public key." }

[ordered]@{
    status                 = "NOT EVALUATED"
    repository             = "$url"
    branch                 = "$branch"
    commit                 = "$commit"
    signed_at_utc          = [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ")
    manifest_sha256        = Get-Sha256 $manifest
    signature_sha256       = Get-Sha256 $signature
    public_key_sha256      = Get-Sha256 $publicKey
    signer_fingerprint     = $key
    fingerprint_checked_in = ""
    reviewer               = ""
    release_reference      = ""
} | ConvertTo-Json | Set-Content -LiteralPath $record -Encoding utf8NoBOM

Write-Host "SIGN DONE: $signatures"
Write-Host "Manifest SHA-256: $(Get-Sha256 $manifest)"
Write-Host "Copy the fingerprint and this digest to a record outside this repository."
