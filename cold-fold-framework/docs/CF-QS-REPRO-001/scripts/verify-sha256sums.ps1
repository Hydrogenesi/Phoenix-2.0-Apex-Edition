$root = (Get-Location).Path
$manifest = Join-Path $root "SHA256SUMS.txt"

$listed = [System.Collections.Generic.HashSet[string]]::new()

$results = @(foreach ($line in [System.IO.File]::ReadAllLines($manifest)) {
    if ($line -notmatch '^([0-9a-fA-F]{64})  (.+)$') {
        throw "Malformed hash manifest entry: $line"
    }

    $expected = $Matches[1]
    $relative = $Matches[2]
    if (-not $listed.Add($relative)) { throw "Listed twice: $relative" }
    $path = Join-Path $root $relative

    $status = if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { "MISSING" }
        elseif ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -eq $expected) { "PASS" }
        else { "FAIL" }
    [pscustomobject]@{ File = $relative; Status = $status }
})

if ($results.Count -eq 0) { throw "The hash manifest is empty." }

$results += @(Get-ChildItem -LiteralPath $root -Recurse -File -Force | ForEach-Object {
    $relative = [System.IO.Path]::GetRelativePath($root, $_.FullName).Replace('\','/')
    if ($relative -ne "SHA256SUMS.txt" -and
        $relative -notmatch '(^|/)\.git(/|$)' -and
        -not $listed.Contains($relative)) {
        [pscustomobject]@{ File = $relative; Status = "UNEXPECTED" }
    }
})

$problems = @($results | Where-Object Status -ne "PASS")
$problems | Format-Table -AutoSize

if ($problems.Count -gt 0) {
    throw "SHA-256 verification failed: $($problems.Count) problem(s)."
}

Write-Host "PASS: $($results.Count) files verified."
