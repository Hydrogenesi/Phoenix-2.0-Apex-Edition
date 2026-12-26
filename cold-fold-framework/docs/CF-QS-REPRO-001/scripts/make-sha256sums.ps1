$root = (Get-Location).Path
$out = Join-Path $root "SHA256SUMS.txt"

$files = Get-ChildItem -LiteralPath $root -Recurse -File -Force |
    Where-Object {
        $relative = [System.IO.Path]::GetRelativePath($root, $_.FullName)
        $relative -ne "SHA256SUMS.txt" -and
        $relative -notmatch '(^|[\\/])\.git([\\/]|$)'
    } |
    Sort-Object FullName

$lines = foreach ($file in $files) {
    $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    $relative = [System.IO.Path]::GetRelativePath($root, $file.FullName).Replace('\','/')
    "$hash  $relative"
}

[System.IO.File]::WriteAllLines(
    $out,
    [string[]]$lines,
    [System.Text.UTF8Encoding]::new($false)
)

Write-Host "SHA-256 manifest generated: $out"
