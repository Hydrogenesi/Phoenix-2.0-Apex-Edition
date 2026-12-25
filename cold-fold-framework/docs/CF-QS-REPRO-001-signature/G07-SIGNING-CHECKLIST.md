# Cold Fold G07: GPG signing checklist

**Status:** NOT EVALUATED  
**Environment:** Windows, PowerShell 7

This folder sits outside the hashed package, so ticking a box or adding a signature here does not change the hashes. Run every command from `cold-fold-framework/docs/CF-QS-REPRO-001/`.

Never commit private signing keys or passphrases. The scripts never read either: GPG asks for the passphrase itself.

## 1. Prepare

- [ ] Correct repository, branch and full commit SHA confirmed: `git remote -v`, `git status -sb`, `git rev-parse HEAD`.
- [ ] GPG installed, and the full fingerprint of the signing key confirmed: `gpg --list-secret-keys --fingerprint`.
- [ ] Fingerprint and manifest digest stored in a record outside this repository.
- [ ] Evidence files and `SHA256SUMS.txt` final, and committed.
- [ ] Repositories and histories kept separate.

The public key file shows the name and email in the key. Check that you are happy to publish both before you commit it.

If `gpg` is not found, use its full path. Git for Windows includes one at `C:\Program Files\Git\usr\bin\gpg.exe`. Gpg4win keeps its keys in a different folder, so a key made with one is not visible to the other. Both scripts accept `-Gpg <full path>`.

## 2. Sign

```powershell
pwsh -NoProfile -File .\scripts\sign-manifest.ps1 -Fingerprint "<full fingerprint>"
```

It stops if HASH-01 to HASH-04 fail, if the evidence is not committed, or if a signature already exists.

- [ ] Manifest signed with the private key.
- [ ] Detached signature made: `SHA256SUMS.txt.asc`.
- [ ] Only the public key exported: `signing-key.pub.asc`.
- [ ] Both stored here, outside the hashed package.

## 3. Verify

```powershell
pwsh -NoProfile -File .\scripts\verify-sha256sums.ps1
```

```powershell
pwsh -NoProfile -File .\scripts\verify-signature.ps1 -TrustedFingerprint "<from the outside record>" -ExpectedDigest "<from the outside record>"
```

- [ ] HASH-01: The manifest exists, is valid, and has no duplicate or unsafe paths.
- [ ] HASH-02: Every listed file exists.
- [ ] HASH-03: All SHA-256 digests match.
- [ ] HASH-04: No unexpected files in the package.
- [ ] HASH-05: The signature verifies, the signer matches the trusted fingerprint, and the manifest matches the trusted digest.
- [ ] HASH-06: Code, environment, inputs, outputs and scientific provenance reviewed in full by a reviewer.

## 4. Preserve evidence

`sign-manifest.ps1` writes `release-record.json`. `verify-signature.ps1` writes a log with the UTC time and exit codes.

- [ ] Repository URL and full commit SHA recorded (`release-record.json`).
- [ ] Manifest and signature digests recorded (`release-record.json`).
- [ ] Signer fingerprint recorded, and where it was checked (`fingerprint_checked_in`).
- [ ] Logs of both checks saved, with exit codes and UTC time.
- [ ] Reviewer and release or deposit reference recorded.

## 5. Acceptance gate

- **PASS:** HASH-01 to HASH-06 all pass, with evidence.
- **FAIL:** Any required integrity check fails.
- **NOT EVALUATED:** Required evidence or verification is incomplete.

G08 stays blocked until G01 to G07 pass and independent scientific reproduction demonstrates robust conclusions. A valid signature shows who signed the files and that they have not changed since. It does not show that the science is right.
