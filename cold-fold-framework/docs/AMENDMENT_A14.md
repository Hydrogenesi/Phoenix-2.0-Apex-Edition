# Amendment A14: Q_s mass floor, mock halo masses and mock magnitudes

Approved by the author ("Approve A14"), 25 Dec 2026 (UTC). To be copied into the live preregistration. The code is `features.py`, `mock_halos.py` and `mock_photometry.py` in `cold_fold_signatures`. No real mock, IllustrisTNG or survey galaxy has been used.

## Amendment text

**A14. Q_s mass floor, mock halo masses and mock magnitudes (approved 25 Dec 2026).**

- *Mass floor:* Q_s uses only galaxies with log10(M*/M_sun) >= 10.0, in the survey (MASS_CG) and in the mocks (A12 stellar mass). H and B are unchanged. The rule of at least 1,000 galaxies applies after this cut.
- *Halo resolution:* Q_s is evaluated with the fast mocks only if they pass V6 in every mass bin from 10^11.5 M_sun up. Otherwise the registered boxes-only fallback is used.
- *Halo masses, base boxes:* the AbacusSummit L1 mass is used as the virial mass, without correction.
- *Halo masses, fast mocks:* friends-of-friends masses are mapped to L1 masses by matching cumulative number density. One map is built from the average of ph000-ph019 and of the calibration mocks, at the same redshift. It is frozen before ph020-ph024 are opened, and it is the same for every mock. V6 is still judged on the masses before the map, as registered.
- *IllustrisTNG match:* each mock galaxy takes one TNG100-1 galaxy, drawn at random from those within 0.1 dex in stellar mass and 0.2 dex in the galaxy's own peak halo mass. If there are fewer than 10, it is drawn from the 10 nearest, with differences measured in units of those two widths.
- *Magnitude:* the TNG galaxy's rest-frame r magnitude with dust (Nelson et al. 2018, Model C, first projection) is shifted by -2.5 times the difference in log stellar mass, mock minus TNG. The distance modulus (AbacusSummit c000) and the K-correction of Chilingarian et al. 2010 (Tables A2 and A3, SDSS g and r) are then added.
- *Limit:* r < 19.0, the Galaxy Zoo DESI limit, for survey and mocks. Both use the same convention for dust in the Milky Way. The same magnitude sets the flux injected into the DR9 image.
- *No tuning:* the magnitudes are not adjusted to make V8 pass.

These draws are seeded for each mock from master seed 20261203. The TNG match is drawn together with the A13 peak mass and the A12 offset, and redrawn with them. No survey statistic had been computed when this was chosen.

## Why a mass floor

The preregistration gives the size of the fast mocks but not their number of particles, so it does not say which halos they resolve.

The tests are `scripts/mass_floor.py`. They use made-up galaxies only, with an r < 19 limit and centrals only. In each row the mocks have the fault named and the survey does not. Each cell gives Q_s with no signal / with a real signal of 1.10, with a random error of a few thousandths.

| Fault in the mocks | Floor 10^9.0 | Floor 10^9.5 | Floor 10^10.0 |
|---|---|---|---|
| None | 1.000 / 1.096 | 1.000 / 1.095 | 1.004 / 1.098 |
| No halos below 10^11.04 | 0.997 / 1.091 | 1.001 / 1.096 | 1.001 / 1.095 |
| No halos below 10^11.5 | 0.929 / 1.009 | 0.993 / 1.085 | 1.005 / 1.099 |
| No halos below 10^11.8 | 0.825 / 0.886 | 0.930 / 1.008 | 1.006 / 1.098 |
| 0.25 mag too faint | 0.992 / 1.085 | 0.993 / 1.087 | 1.004 / 1.098 |
| 0.25 mag too bright | 1.007 / 1.104 | 1.005 / 1.102 | 1.001 / 1.094 |
| Mass-to-light trend +0.1 dex per dex | 1.010 / 1.108 | 1.002 / 1.098 | 1.002 / 1.096 |
| Mass-to-light trend -0.1 dex per dex | 0.991 / 1.084 | 0.999 / 1.093 | 0.999 / 1.093 |

Survey galaxies kept: 879,617, 741,006, 468,882

In an earlier test with no floor at all, missing halos below 10^11.5 gave 0.842 / 0.907, so a real signal would be lost.

**What it costs:** in this test, the 10^10 floor keeps about half of the galaxies above 10^9 (468,882 of 879,617). The real survey share has not been measured. Q_s would then say nothing about galaxies below 10^10 M_sun.

## Why the halo mass rules

- **AbacusSummit masses are already close.** Its L1 halos use a density threshold that scales with cosmology like a virial one. Assuming the standard scaling, I calculate that the masses are 0.010 to 0.017 dex below the A11 definition at z = 0.1. In an earlier test with no floor, a mass shift of 0.02 to 0.10 dex moved Q_s by about 0.001.
- **Friends-of-friends masses are different.** Matching by number density corrects the average without using any survey data. Using one map for all mocks keeps the real differences between mocks.

## What the fast mocks need

With 640 h^-1 Mpc boxes, the smallest halo of 35 particles is:

| Particles per side | Smallest halo (log10 M_sun) |
|---|---|
| 1024 | 12.04 |
| 1280 | 11.75 |
| 1536 | 11.51 |
| 2048 | 11.14 |

So 10^11.5 needs about 1536 particles per side, if 35 particles are enough for a FastPM halo. That has to be tested. **10,000 runs of that size may be too expensive.** If so, the fallback applies.

## Weak points

1. **V6 may fail as registered.** It compares friends-of-friends masses with a different kind of halo mass, and requires 10% agreement. Judging it after the map would be easier to pass, but that changes a registered test. That has not been done.
2. **V8 may fail.** IllustrisTNG brightness has to match the survey's within 5% in every bin, without tuning. If it fails, the fast mocks are dropped for all three statistics.
3. **The survey contains only spirals.** A11 to A14 describe all galaxies. The rule for choosing spirals among the mock and TNG galaxies is still missing, and its effect has not been tested.
4. **SDSS and Legacy Surveys r filters differ slightly.** The rule ignores this. The 0.25 mag tests above suggest that it matters little at the 10^10 floor.
5. **To confirm on download:** whether the Galaxy Zoo DESI r magnitude is corrected for Milky Way dust, the exact AbacusSummit density threshold, and whether the TNG magnitudes are absolute.
6. **Galaxy Zoo DESI also removes very compact sources** (surface brightness brighter than 18 mag per square arcsecond). The rule ignores this.
7. **Satellites were not in this test.** A13 tested them separately, with simple mass limits.

## Sources

- Walmsley et al. 2023, arXiv:2309.11425: the r < 19.0 limit and the surface brightness cut.
- AbacusSummit documentation, CompaSO halo finder: density thresholds and the 35-particle limit.
- IllustrisTNG data specifications, catalogue (k): magnitudes with dust, available for TNG100-1 at z = 0 and 0.1.
- Chilingarian et al. 2010, arXiv:1002.2360: K-corrections.

## Notes from building it

- **K-corrections come in two versions.** The rule names the tables of the 2010 paper. The authors' website code has since moved to other coefficients. For z of 0.02 to 0.10 and g - r of 0.3 to 1.0, the two differ by at most 0.05 mag in r. The code uses the 2010 tables, as approved.
- **"Calibration mocks"** in the halo mass rule is read as the registered calibration set, mocks 5,001 to 10,000.
- **Very rare halos** (fewer than 10 in all the boxes together) take the mass shift of the last well-sampled mass.
- **Halos smaller than any that can be matched** get no mass and cannot be used.
