# Cold Fold Q_s Reproducibility Manifest

**Manifest ID:** `CF-QS-REPRO-001`  
**Version:** `0.5.0-draft` (adds GPG signing to 0.4.0-draft, from the author's G07 signing checklist)  
**Status:** DRAFT / NOT SCIENTIFICALLY VALIDATED  
**Project:** Cold Fold Framework  
**Purpose:** Reproduce and independently audit the Q_s analysis.

What has been run so far is software tests on made-up data. No Q_s value exists for real mocks or for the survey.

## 1. Source and repository provenance

| Field | Value |
|---|---|
| Primary repository | `Hydrogenesi/Phoenix-2.0-Apex-Edition`, folder `cold-fold-framework/` (changed from 0.2.0 and confirmed, see below) |
| Repository URL | https://github.com/Hydrogenesi/Phoenix-2.0-Apex-Edition |
| Branch | `cold-fold/b06-shape-pipeline` (draft pull request 175, not merged) |
| Full commit SHA | `5e564793743e866fa0c7fb2e83c68888d6b68f30` |
| Release tag | None |
| Working tree state | Clean. Tests ran on a `git archive` export of the commit |
| Export (tar) SHA-256 | `a5ba54db51e556f6fb7940478b511f530af9dfb826addb5d3b6420a0b82f7c8c` |
| Source Gist | https://gist.github.com/Hydrogenesi/7e26b9eef74535beb362f1283fc1ba80 (read 2026-12-25; SHA-256 of the raw text `4fb6e880f47d2d62789326610c5716ea6f10c6441ce619dca970d2e54fd411b8`) |
| Execution timestamp (UTC) | 2026-12-25T10:07:49Z to 2026-12-25T10:08:37Z |
| Operator | Claude Code, at the author's request |

**Why the repository changed.** Version 0.2.0 proposed `sidestepinstructor/cold-fold-framework`. On 2026-12-25 its `main` (`33f76c8`) and `cold-fold-submission-check` (`d7064d9`) branches held only `cold_fold_signatures/__init__.py` and `statistics.py`. The feature, shape, image and injection code that Q_s needs is only on the branch above. The author confirmed the change on 2026-12-25 ("Confirm Phoenix").

**Repository boundary:** External Phoenix, Hydrogenesi, Dragon, TUA and Einstein Engine dependencies must be identified by their own repository URL, full commit SHA, version and file hash. No repository merging or history rewriting is authorized. The Q_s code imports none of them.

## 2. Execution environment

| Field | Value |
|---|---|
| Operating system | Ubuntu 24.04.5 LTS, x86-64, cloud container |
| Python version | 3.13.18 |
| Dependencies | `environment-freeze.txt`, SHA-256 `d4562024035f0cebf0dddd970c493a3583f8893550d52a1353e28553bc533c72`. This lists installed versions; it is not a lockfile with package hashes |
| Container image and digest | NOT RECORDED |
| Execution command | The first line of each file in `logs/`, run from `cold-fold-framework/` with `OMP_NUM_THREADS=1` |
| Random seed | Master seed 20261203 in the recovery scripts; `derive_seed` in `statistics.py` gives each stream its own seed. Tests use fixed seeds in the test files |
| Configuration file and SHA-256 | None. Settings are constants in the code |
| Exit code | 0 for all four test groups |
| Execution log | `logs/`: 230 passed, 1 skipped |

## 3. Input data registry

| Dataset ID | Source/version | Role | Units | SHA-256 |
|---|---|---|---|---|
| INPUT-001 | DESI DR1 `dr1_galaxy_stellarmass_lineinfo_v1.0.fits`, column MASS_CG | Galaxy stellar masses | Solar masses. Linear or logarithmic, and the assumed h: TO CONFIRM | NOT DOWNLOADED |
| INPUT-002 | IllustrisTNG galaxies matched in stellar and halo mass, injected into DR9 images | B06 populations | TO RECORD | NOT DOWNLOADED |
| INPUT-003 | Mocks 1-5,000 (reference) and 5,001-10,000 (calibration). Fallback: phases ph000-ph009 and ph010-ph019 | Calibration | Features in section 4 | NOT AVAILABLE |
| INPUT-004 | DESI DR1 and DR9 survey galaxies | Held-out observations | Features in section 4 | BLINDED: do not measure before unblinding |
| INPUT-005 | Behroozi et al. 2019, arXiv 1806.07893 source, `smhm_fits.tex` | Relation coefficients | log10 solar masses | `1dbe3825d60e62464a07b76cd01d0d0224e37c0c2afc73172faa7680a18b6a60` |
| INPUT-006 | UniverseMachine `gen_smhm.py` | Check of the relation | log10 solar masses | `f63211588698beed2b25cc558deabd270f55a11f7913642b5ed1370b84595a3c` |

Document source provenance, selection criteria, missing data, transformations and overlapping records for each dataset when it is obtained.

## 4. Mathematical and physical definitions

As implemented at the recorded commit. Paths are relative to `cold-fold-framework/`. A10 and A11 are approved amendments that are not yet in the live preregistration.

| Item | Implemented definition | Code |
|---|---|---|
| Q_s | tr(Sigma_mock) / tr(Sigma_obs) over (log M, lambda_spin, e, c). Null value 1. Features are scaled by the pooled standard deviations of the reference mocks; tr(Sigma_mock) is the mean of the reference mocks' traces | `cold_fold_signatures/features.py`: `q_s_over_mocks`, `QsReference`; `statistics.py`: `secretion_covariance_ratio` |
| lambda_spin | R_e / R_vir, both in physical kpc | `cold_fold_signatures/features.py`: `q_s_feature_sample` |
| e, R_e, c | e = sqrt(1 - q^2); R_e = r50; c = r90 / r50; all corrected for the PSF (A1, A10) | `cold_fold_signatures/shapes.py`: `measure_shape` |
| Stellar-to-halo mass relation | Median relation of Behroozi et al. 2019, Appendix J, first row (observed mass, all galaxies, centrals and satellites, no intrahalo light), at each galaxy's redshift, inverted by bisection (A11) | `cold_fold_signatures/features.py`: `stellar_mass`, `halo_mass` |
| Coefficients | epsilon: -1.435, 1.831, 1.368, -0.217. M_1: 12.035, 4.556, 4.417, -0.731. alpha: 1.963, -2.316, -1.732, 0.178. beta: 0.482, -0.841, -0.471. log gamma: -1.034, -3.100, -1.055. delta: 0.411. Masses in solar masses, not per h | `cold_fold_signatures/features.py`: `SMHM`, `SMHM_DELTA` |
| Scatter model | **None.** Each galaxy gets the halo mass at which the median relation equals its stellar mass. Selection and scatter bias this inference | `cold_fold_signatures/features.py`: `halo_mass` |
| Selection function | 0.02 <= z < 0.10; usable shape; halo mass within 10^10.5 to 10^15 solar masses; at least 1,000 galaxies with all four features. Minimum signal-to-noise: NOT SET | `cold_fold_signatures/features.py`: `q_s_feature_sample`, `q_s_over_mocks` |
| Halo mass definition | Peak historical halo mass, Bryan & Norman 1998 overdensity | From the published relation |
| Virial radius | Radius enclosing that mass at the Bryan & Norman 1998 overdensity, at the galaxy's redshift (A11) | `cold_fold_signatures/features.py`: `virial_radius_kpc` |
| Mass/radius conversions | Angle to kpc with the angular-diameter distance | `cold_fold_signatures/features.py`: `angular_size_kpc` |
| Cosmology | AbacusSummit c000: H0 = 67.36, Omega_m = 0.3152, flat, neutrinos counted as matter (A11). The relation was fitted by its authors with Omega_m = 0.307, h = 0.678 | `cold_fold_signatures/features.py`: `COSMOLOGY` |
| Uncertainty propagation | **None for Q_s** | Not implemented |
| Significance | Upper tail, p = (1 + number of calibration mocks at least as extreme) / (1 + N) | `statistics.py`: `empirical_p_value` |

## 5. Validation gate register

Every gate stays NOT EVALUATED. The third column is evidence for a reviewer, not a decision.

| Gate | Required verification | Evidence so far | Missing | Status |
|---|---|---|---|---|
| G01 | Catalog and mock metadata verified | File, column and mock ranges named | Files, hashes, MASS_CG units and h | NOT EVALUATED |
| G02 | Stellar-to-halo mass inference tested for scatter and selection effects | The median relation matches the authors' script to 2e-6 dex. A study on made-up galaxies (`docs/HALO_SCATTER.md`, commit `a0c6133`) found that unequal scatter in the mocks and the survey biases Q_s | A run on real mocks; a scatter value for the mocks | NOT EVALUATED |
| G03 | Halo mass and virial radius definitions aligned | Both use Bryan & Norman 1998; tested against the formula | Independent review | NOT EVALUATED |
| G04 | Q_s, uncertainty and significance recomputed | On made-up mocks the null centres on 1 and an injected 1.10 is recovered within 2% | Real mocks; an uncertainty method | NOT EVALUATED |
| G05 | Cosmology sensitivity and B06 populations evaluated | None | IllustrisTNG data; the sensitivity runs | NOT EVALUATED |
| G06 | Calibration and held-out observations kept separate | The code refuses survey data and held-out phases, and keeps reference and calibration mocks apart | Review on real data | NOT EVALUATED |
| G07 | Coefficients, conversions, code, inputs, outputs and sensitivity evidence recorded | Coefficients, conversions and code recorded here | Inputs, outputs, sensitivity evidence | NOT EVALUATED |
| G08 | Uncertainty-aware end-to-end robustness demonstrated | None | Everything above | NOT EVALUATED |

### Integrity sub-gates of G07

From the author's 0.3.0-draft. The script result is evidence; a reviewer decides the status.

| Sub-gate | Check | Made by | Status |
|---|---|---|---|
| HASH-01 | The hash manifest exists, is not empty, and has only well-formed, safe, unique paths | `verify-sha256sums.ps1` | NOT EVALUATED |
| HASH-02 | Every recorded file is present | `verify-sha256sums.ps1` | NOT EVALUATED |
| HASH-03 | Every recorded file matches its hash | `verify-sha256sums.ps1` | NOT EVALUATED |
| HASH-04 | The folder has no unlisted files | `verify-sha256sums.ps1` | NOT EVALUATED |
| HASH-05 | The GPG signature is valid, the signer matches an independently trusted fingerprint, and the hash manifest matches an independently trusted digest | `verify-signature.ps1` | NOT EVALUATED |
| HASH-06 | The complete provenance record has been reviewed | Reviewer | NOT EVALUATED |

For each gate, record: test ID and exact command; input and output artifact paths; SHA-256 hashes; observed result; acceptance criterion and outcome; reviewer and review date.

## 6. Sensitivity and uncertainty results

| Run ID | Model/configuration | Q_s | Uncertainty | Significance | Result artifact |
|---|---|---|---|---|---|
| RUN-001 | Baseline: section 4 as written | PENDING | PENDING | PENDING | PENDING |
| RUN-002 | Scatter variation | PENDING | PENDING | PENDING | PENDING |
| RUN-003 | Selection variation | PENDING | PENDING | PENDING | PENDING |
| RUN-004 | Mass/radius definition variation | PENDING | PENDING | PENDING | PENDING |
| RUN-005 | Cosmology variation | PENDING | PENDING | PENDING | PENDING |
| RUN-006 | Held-out evaluation | BLINDED | BLINDED | BLINDED | BLINDED |

Record actual alternatives and parameter ranges before execution.

**Proposed order, for the author to confirm.** RUN-001 to RUN-005 use mocks only and finish before the freeze. RUN-006 runs once, after unblinding, with the frozen baseline. The variations report robustness; they must not be used to choose a baseline after seeing the survey result.

## 7. Artifact integrity

**Hash algorithm:** SHA-256  
**Hash manifest:** `SHA256SUMS.txt`, covering this package only  
**Shell:** PowerShell 7

From this package's folder:

```powershell
pwsh -NoProfile -File .\scripts\verify-sha256sums.ps1
```

To make a new hash manifest after the files are final:

```powershell
pwsh -NoProfile -File .\scripts\make-sha256sums.ps1
```

**Signing.** The author signs `SHA256SUMS.txt` with GPG. The signature, public key, release record and logs go in `../CF-QS-REPRO-001-signature/`, outside the hashed files. The steps are in `G07-SIGNING-CHECKLIST.md` there. `verify-signature.ps1` checks HASH-05. It exits with 0 for a pass, 1 for a failure, and 2 if a trusted value is missing. The signing scripts were tested with throwaway keys on PowerShell 7.5.4 for Linux in 21 good and tampered cases. They have not been run on Windows.

`make-sha256sums.ps1` is section 7.3 of the author's drafts, unchanged. `verify-sha256sums.ps1` joins sections 7.4 to 7.6 of the 0.3.0-draft in one script. It also fails on an empty hash manifest, and it takes the digest as an option instead of prompting. It was tested on PowerShell 7.5.4 for Linux with 16 good and tampered cases. It has not been run on Windows.

**Line endings.** Git on Windows can convert line endings, so the same commit can give different hashes on Windows and Linux. To hash source code, export it first:

```powershell
git -c core.autocrlf=false archive --format=tar --output=snapshot.tar 5e564793743e866fa0c7fb2e83c68888d6b68f30
```

Store the SHA-256 of `SHA256SUMS.txt` outside this folder, in a separately versioned release record. The digest used for HASH-05 must come from that record. Record the output of each verification, its time, the repository revision and the reviewer.

**Limit:** Matching hashes establish file integrity relative to the recorded manifest, not scientific correctness, source authenticity, or independent reproduction.

## 8. Independent reproduction

A reviewer must be able to:

1. Retrieve the exact code revision.
2. Verify input hashes and the evidence inventory.
3. Reconstruct the documented environment.
4. Run the recorded commands.
5. Reproduce outputs within documented numerical tolerances.
6. Recalculate uncertainty and significance.
7. Evaluate G01 to G07, including HASH-01 to HASH-06.
8. Evaluate G08 only after all prerequisite gates pass.

Today a reviewer can do steps 1 and 4 for the software tests, and step 3 except for the container image and package hashes. The other steps need the real inputs.

## 9. Final acceptance record

**Decision:** NOT EVALUATED  
**Scientific acceptance:** NOT GRANTED  
**Reviewer:** UNASSIGNED  
**Review date:** NOT RECORDED

Acceptance requires verified provenance, reproducible execution, documented uncertainty and robust end-to-end comparisons. Any unresolved failed or unevaluated gate blocks final scientific acceptance.

**Conditions for G08**

- [ ] G01 to G06 passed with supporting scientific evidence.
- [ ] G07 passed, including all integrity sub-gates.
- [ ] Independent reproduction completed successfully.
- [ ] Uncertainty-aware end-to-end comparisons demonstrate robust conclusions.
- [ ] Final reviewer approval and evidence recorded.

**Failure rule:** Any failed integrity check blocks G07 and therefore G08. Missing or unevaluated evidence also prevents final acceptance.

**Final report SHA-256:** PENDING  
**Archive/deposit identifier:** PENDING  
**Approval evidence:** PENDING

---

**Evidence rule:** Report observations, computed results, proposed interpretations and unverified claims separately. Never mark a gate PASS solely because a script exists, completes execution, or produces matching file hashes.
