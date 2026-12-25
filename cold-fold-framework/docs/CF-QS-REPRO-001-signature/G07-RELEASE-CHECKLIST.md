# Cold Fold G07: Signed Evidence Release Checklist

**Release ID:** CF-QS-RELEASE-____  
**Version/Tag:** __________  
**Repository:** https://github.com/Hydrogenesi/Phoenix-2.0-Apex-Edition  
**Branch:** `cold-fold/b06-shape-pipeline` (draft pull request 175, not merged)  
**Full commit SHA:** `fc2ea21f6e809b7f2360c9ee30dee23b079feb6e` (provisional, see below)  
**Release date (UTC):** __________  
**Operator:** __________  
**Status:** NOT EVALUATED

The commands for each step are in [G07-SIGNING-CHECKLIST.md](G07-SIGNING-CHECKLIST.md).

**Provisional values, recorded 2026-12-25.** The commit above is the last one that changed `CF-QS-REPRO-001/`. At that commit the SHA-256 of `SHA256SUMS.txt` is `5fbd3479d58bb9f54b5431396f5433beae4ee6c3a57f3433dcd8b158022ca331`. Both will change if the evidence changes before the release, so update them when the evidence is final. This file is in the same repository as the evidence, so it does not count as the independent record that HASH-05 needs.

## 1. Pre-release verification

- [ ] Correct repository, branch and commit confirmed.
- [ ] Working-tree status recorded.
- [ ] GPG installed and trusted signing fingerprint verified.
- [ ] Evidence files finalized.
- [ ] `SHA256SUMS.txt` generated.
- [ ] Repository histories remain separate.

## 2. Cryptographic signing

- [ ] Manifest signed with authorized private GPG key.
- [ ] Detached signature `SHA256SUMS.txt.asc` created.
- [ ] Public verification key exported.
- [ ] Private key and passphrase kept secure.
- [ ] Signature and public key stored separately from the hashed evidence payload.

## 3. Mandatory G07 integrity gates

- [ ] **HASH-01:** Manifest valid, with no duplicate or unsafe paths.
- [ ] **HASH-02:** All listed evidence files exist.
- [ ] **HASH-03:** Every SHA-256 digest matches.
- [ ] **HASH-04:** No unexpected files within declared evidence scope.
- [ ] **HASH-05:** GPG signature valid; signer fingerprint and manifest digest match independently trusted records.
- [ ] **HASH-06:** Code revision, environment, inputs, outputs, coefficients, conversions and scientific provenance reviewed.

## 4. Release evidence package

- [ ] Repository URL and full commit SHA recorded.
- [ ] Manifest SHA-256 recorded.
- [ ] Signature SHA-256 recorded.
- [ ] Trusted signer fingerprint recorded.
- [ ] Verification logs and exit codes preserved.
- [ ] UTC execution timestamp recorded.
- [ ] Reviewer and approval evidence recorded.
- [ ] Release or deposit reference recorded.

## 5. Release approval

| Gate | Status |
|---|---|
| GPG signature verification | NOT EVALUATED |
| SHA-256 integrity verification | NOT EVALUATED |
| G07 provenance verification | NOT EVALUATED |
| Independent reproduction | NOT EVALUATED |
| G08 scientific acceptance | NOT EVALUATED |

**Release decision:** HOLD

- [ ] All G07 integrity requirements passed.
- [ ] Evidence package independently reviewed.
- [ ] Release authorization documented.
- [ ] Scientific acceptance recorded separately from cryptographic integrity.

**Reviewer:** __________  
**Approval date (UTC):** __________  
**Release/deposit URL:** __________  
**Final evidence SHA-256:** __________

---

**Acceptance rule:** Any failed or unevaluated mandatory G07 check blocks signed-evidence release approval. G08 scientific acceptance additionally requires G01–G07 to pass and independent uncertainty-aware reproduction to demonstrate robust conclusions.

**Security rule:** Never publish private signing keys or passphrases.
