# Checks HASH-05: the signature on SHA256SUMS.txt, who signed it, and its digest.
# Take both trusted values from a record outside this repository, never from the
# signature folder. Exit code: 0 pass, 1 fail, 2 not evaluated.
param(
    [string]$TrustedFingerprint,
    [string]$ExpectedDigest,
    [string]$EvidenceDir = (Split-Path $PSScriptRoot -Parent),
    [string]$SignatureDir,
    [string]$Gpg
)
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "gpg-common.ps1")

function Test-Signature {
    if (-not $TrustedFingerprint -or -not $ExpectedDigest) {
        return 2, "NOT EVALUATED: Give -TrustedFingerprint and -ExpectedDigest from an independent record."
    }
    $trusted = Get-Fingerprint $TrustedFingerprint
    foreach ($file in $manifest, $signature, $publicKey) {
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { return 1, "FAIL: Missing $file" }
    }
    if ((Get-Sha256 $manifest) -ne $ExpectedDigest.Trim()) { return 1, "FAIL: The manifest digest differs from the trusted digest." }

    # An empty, temporary keyring, so that keys on this computer cannot affect the result.
    $keyring = Join-Path ([System.IO.Path]::GetTempPath()) ("cfv-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
    New-Item -ItemType Directory -Path $keyring | Out-Null
    try {
        if (-not $IsWindows) { chmod 700 $keyring }
        $common = "--homedir", (ConvertTo-GpgPath $gpgPath $keyring), "--no-options", "--batch", "--no-autostart"
        & $gpgPath @common --quiet --import (ConvertTo-GpgPath $gpgPath $publicKey) 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) { return 1, "FAIL: The public key file could not be read." }
        $status = @(& $gpgPath @common --status-fd 1 --verify (ConvertTo-GpgPath $gpgPath $signature) (ConvertTo-GpgPath $gpgPath $manifest) 2>$null)
        $code = $LASTEXITCODE
    }
    finally { Remove-Item -LiteralPath $keyring -Recurse -Force -ErrorAction Ignore }

    $script:gpgStatus = $status
    $script:gpgExitCode = $code
    if ($code -ne 0) { return 1, "FAIL: The signature is not valid." }
    $valid = @($status -match '^\[GNUPG:\] VALIDSIG ')
    if ($valid.Count -ne 1 -or @($status -match '^\[GNUPG:\] GOODSIG ').Count -ne 1) {
        return 1, "FAIL: Expected one good signature from a key that is neither expired nor revoked."
    }
    $fields = $valid[0] -split ' '
    if ($trusted -notin $fields[2], $fields[-1]) { return 1, "FAIL: Signed by $($fields[-1]), not by the trusted key." }
    return 0, "PASS: Valid signature by $trusted, and the digest matches the trusted record."
}

$evidence = Get-FullPath $EvidenceDir
if (-not $SignatureDir) { $SignatureDir = "$evidence-signature" }
$signatures = Get-FullPath $SignatureDir
$manifest = Join-Path $evidence "SHA256SUMS.txt"
$signature = Join-Path $signatures "SHA256SUMS.txt.asc"
$publicKey = Join-Path $signatures "signing-key.pub.asc"
$gpgPath = Find-Gpg $Gpg
$gpgStatus = @()
$gpgExitCode = "not run"

try { $exitCode, $message = Test-Signature }
catch { $exitCode, $message = 1, "FAIL: $($_.Exception.Message)" }
Write-Host "HASH-05 $message"

if (Test-Path -LiteralPath $signatures -PathType Container) {
    $time = [DateTime]::UtcNow
    $log = Join-Path $signatures "verify-signature-$($time.ToString('yyyyMMddTHHmmssfffZ')).log"
    @(
        "UTC time: $($time.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
        "GPG: $((& $gpgPath --version | Select-Object -First 1))"
        "Trusted fingerprint given: $TrustedFingerprint"
        "Trusted digest given: $ExpectedDigest"
        "GPG exit code: $gpgExitCode"
        $gpgStatus -match '^\[GNUPG:\] (VALIDSIG|BADSIG|ERRSIG|EXPKEYSIG|REVKEYSIG|EXPSIG)'
        "HASH-05 $message"
        "Exit code: $exitCode"
    ) | Set-Content -LiteralPath $log -Encoding utf8NoBOM
    Write-Host "Log: $log"
}
exit $exitCode
