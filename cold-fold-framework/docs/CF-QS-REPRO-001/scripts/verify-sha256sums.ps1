# Checks HASH-01 to HASH-04 for the current folder. With -ExpectedDigest, taken from a
# trusted record kept outside this folder, it also checks the digest part of HASH-05.
# verify-signature.ps1 checks the whole of HASH-05.
param([string]$ExpectedDigest)

$root = (Get-Location).Path
$manifest = Join-Path $root "SHA256SUMS.txt"
if (-not (Test-Path -LiteralPath $manifest -PathType Leaf)) { throw "HASH-01 FAIL: Manifest missing." }

$listed = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
$entries = @(foreach ($line in [System.IO.File]::ReadAllLines($manifest)) {
    if ($line -notmatch '^([0-9a-fA-F]{64})  (.+)$') { throw "HASH-01 FAIL: Malformed entry: $line" }
    $expected, $relative = $Matches[1], $Matches[2]
    if ($relative -match '[\\:]' -or $relative.StartsWith('/') -or $relative -match '(^|/)\.\.?(/|$)') {
        throw "HASH-01 FAIL: Unsafe path: $relative"
    }
    if (-not $listed.Add($relative)) { throw "HASH-01 FAIL: Duplicate path: $relative" }
    [pscustomobject]@{ Expected = $expected; File = $relative }
})
if ($entries.Count -eq 0) { throw "HASH-01 FAIL: The manifest is empty." }
Write-Host "HASH-01 PASS: $($entries.Count) well-formed entries."

$problems = @(foreach ($entry in $entries) {
    $path = Join-Path $root $entry.File
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { "MISSING  $($entry.File)" }
    elseif ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $entry.Expected) { "CHANGED  $($entry.File)" }
})
if ($problems.Count -gt 0) { $problems; throw "HASH-02/03 FAIL: $($problems.Count) missing or changed file(s)." }
Write-Host "HASH-02/03 PASS: Every recorded file is present and matches."

$unexpected = @(Get-ChildItem -LiteralPath $root -Recurse -File -Force |
    ForEach-Object { [System.IO.Path]::GetRelativePath($root, $_.FullName).Replace('\', '/') } |
    Where-Object { $_ -ne "SHA256SUMS.txt" -and $_ -notmatch '(^|/)\.git(/|$)' -and -not $listed.Contains($_) })
if ($unexpected.Count -gt 0) { $unexpected; throw "HASH-04 FAIL: $($unexpected.Count) file(s) not in the manifest." }
Write-Host "HASH-04 PASS: No unlisted files."

if (-not $ExpectedDigest) { Write-Host "HASH-05 NOT EVALUATED: Run verify-signature.ps1."; exit 0 }
if ($ExpectedDigest -notmatch '^[0-9a-fA-F]{64}$') { throw "HASH-05 FAIL: The expected digest is not a SHA-256 value." }
if ((Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash -ne $ExpectedDigest) { throw "HASH-05 FAIL: Manifest digest mismatch." }
Write-Host "HASH-05 NOT EVALUATED: The digest matches, but the signature was not checked. Run verify-signature.ps1."
