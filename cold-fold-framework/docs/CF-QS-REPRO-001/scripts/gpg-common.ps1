# Shared by sign-manifest.ps1 and verify-signature.ps1.

function Find-Gpg([string]$Path) {
    $candidates = @(
        $Path
        (Get-Command gpg -CommandType Application -ErrorAction Ignore | Select-Object -First 1).Source
        "C:\Program Files\GnuPG\bin\gpg.exe"
        "C:\Program Files (x86)\GnuPG\bin\gpg.exe"
        "C:\Program Files\Git\usr\bin\gpg.exe"
    )
    if ($Path) { $candidates = @($Path) }
    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path -LiteralPath $candidate -PathType Leaf)) { return $candidate }
    }
    throw "GPG was not found. Give its full path with -Gpg."
}

# The GPG that comes with Git for Windows reads C:/x as a path inside the current
# folder. It needs /c/x.
function ConvertTo-GpgPath([string]$Gpg, [string]$Path) {
    if ($Gpg -match '[\\/]usr[\\/]bin[\\/]gpg\.exe$' -and $Path -match '^([A-Za-z]):[\\/](.*)$') {
        return "/" + $Matches[1].ToLowerInvariant() + "/" + $Matches[2].Replace('\', '/')
    }
    return $Path
}

function Get-FullPath([string]$Path) {
    return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path).TrimEnd('\', '/')
}

# A short key ID can be forged, so only a full fingerprint is accepted.
function Get-Fingerprint([string]$Text) {
    $fingerprint = ($Text -replace '\s', '').ToUpperInvariant()
    if ($fingerprint -notmatch '^([0-9A-F]{40}|[0-9A-F]{64})$') {
        throw "Give the full key fingerprint (40 or 64 hexadecimal characters), not a short key ID."
    }
    return $fingerprint
}

function Get-Sha256([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
