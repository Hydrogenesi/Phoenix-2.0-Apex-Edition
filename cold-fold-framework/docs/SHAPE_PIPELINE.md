# Shape pipeline (blocker B06): what exists and what is open

**Status: B06 in progress. Not frozen, not complete.** It does not supply the
commit hash for B07. No survey data were used.

## What exists

`cold_fold_signatures/shapes.py` measures one postage stamp, following
prereg amendment A1 (18 Dec 2026) plus the PSF correction of R_e and c that the
author chose on 25 Dec 2026:

| Feature | Measurement |
|---|---|
| e = sqrt(1 - q^2) | PSF-corrected adaptive moments (GalSim HSM, re-Gaussianization) |
| R_e | r50, the radius enclosing 50% of the light, PSF-corrected |
| c | r90 / r50, PSF-corrected |

Every galaxy gets a status. Excluded galaxies return no values and state why:
masked, truncated, no_moments, unresolved, unphysical or no_profile.

The radii are corrected with a multi-Gaussian expansion: the light profiles of
the galaxy and the PSF are fitted as sums of circular Gaussians with
non-negative light, for which blurring has an exact formula. No galaxy type is
assumed.

`e_err` is the scatter of e when noise of the image's own level is added again.
GalSim's own error estimate was 1.3 to 4.5 times too small in simulations.

`cold_fold_signatures/dr9.py` reads one DR9 brick from a local copy and hands
postage stamps to the measurement. It downloads nothing. It was built from the
DR9 documentation and the headers of one real brick, and tested on made-up
bricks. **No survey pixels or galaxies have been read or measured.**

- **PSF:** DR9 publishes the size of the coadd PSF at each pixel, not its
  image. The PSF is therefore the median of nearby bright, unflagged, isolated
  stars in the same coadd. A galaxy with fewer than 5 is excluded (no_psf).
- **Flags that exclude:** BRIGHT, SATUR_R, ALLMASK_R, BAILOUT, MEDIUM, CLUSTER.
- **Neighbours:** a catalogued source with more than 5% of the galaxy's flux
  inside its aperture excludes it.
- **Brick edges:** `read_extended_brick` continues a brick 600 pixels into its
  neighbours. The brick's own pixels are unchanged. Beyond its edge, each pixel
  is resampled from the brick that owns it. A galaxy whose aperture reaches sky
  with no brick on disk is excluded. Every galaxy is measured only in the brick
  that owns it. `neighbour_names` finds the neighbours in DR9's
  `survey-bricks.fits.gz`.
- **Catalogue use:** positions, star/galaxy type and flux only. No shapes.

`cold_fold_signatures/injection.py` puts a galaxy of known shape into an image,
blurred by that image's own star-built PSF, and measures it with the survey
code. It then reports the median bias of e, R_e and c against the 5% limit.
Only injected galaxies are measured. Two limits:

- The same PSF blurs the galaxy and corrects the measurement, so an error in
  the PSF itself would not show up in this test.
- The galaxy's own photon noise is not added.

`cold_fold_signatures/features.py` turns shapes, stellar masses and redshifts
into the four Q_s features and computes Q_s over mocks. The survey and the mocks
use the same feature function:

| Feature | How |
|---|---|
| log M | log10 of the stellar mass in solar masses (survey: MASS_CG) |
| lambda_spin | R_e in kpc at the redshift, divided by R_vir. R_vir comes from log M through the inverted stellar-to-halo relation of Behroozi et al. 2019 |
| e, c | From the shape pipeline |

Only galaxies with log M of at least 10 are used ([amendment A14](AMENDMENT_A14.md)).
Each excluded galaxy is counted with its reason. The Q_s run takes mocks only:
it refuses the held-out phases and any unknown key, so it cannot unblind the
survey. It keeps the reference and calibration mocks apart and sets aside mocks
with fewer than 1,000 usable galaxies. In a test on made-up mocks, the null is
centred on 1 and an injected Q_s of 1.10 is recovered within 2%.

Every measured galaxy now has an S/N: its light divided by the image noise
inside its aperture. It is computed the same way for mocks and survey galaxies.

Install and test:

```bash
pip install -r requirements.txt -r requirements-test.txt -r requirements-governance.txt -r requirements-shapes.txt
python -m pytest -q tests/test_shapes.py tests/test_dr9.py tests/test_injection.py tests/test_brick_edges.py tests/test_features.py
```

## Finding: PSF correction of R_e and c

The prereg requires injection recovery of e, c and R_e with median bias within
5%. Cases over 5%, out of 64 simulated (32 at each S/N):

| Feature | Without correction | With correction | S/N 200 | S/N 50 |
|---|---|---|---|---|
| e (always corrected) | 13 | 13 | 3 | 10 |
| R_e | 53 | 6 | 0 | 6 |
| c | 40 | 8 | 0 | 8 |

The first column used a slightly coarser truth (blurred spheroid cores by up to
4%), which does not change the picture. What remains:

- **Noisy, compact spheroids** (R_e of 1 arcsec, S/N 50): R_e low by up to 14%,
  c by up to 14%. At S/N 200 some of these are close to the 5% limit for c.
- **e of near-round galaxies** (mostly q = 0.95): noise pushes e up from near
  zero. This is a property of e, not of the PSF correction.

An S/N cut would remove most of these. Survey and mock galaxies are measured
the same way, so they share these biases if the mocks match the survey.

## Amendment A10: approved by the author, 25 Dec 2026 (UTC)

Not yet copied into the preregistration document.

> **A10. PSF correction of R_e and c (approved 25 Dec 2026).** R_e and c are
> corrected for the image PSF, as e already is. The azimuthally averaged light
> profiles of the galaxy and the PSF are fitted with non-negative
> multi-Gaussian expansions; r50 and r90 are taken from the galaxy profile
> without the PSF. The same code measures survey and mock galaxies. Reason: in
> simulations without survey data, uncorrected R_e and c exceeded the 5%
> recovery limit for most small galaxies. This extends A1, which corrected e
> only. No survey statistic had been computed.

## Working settings, accepted by the author on 25 Dec 2026 (UTC)

For the mock tests. They can change until the pipeline is frozen.

| Setting | Value |
|---|---|
| Total light | Light inside two Petrosian radii, circular apertures, threshold 0.2 (SDSS definition) |
| Size cut | HSM resolution factor of at least 1/3 |
| Stars for the PSF | At least 5 usable stars near the galaxy |
| Neighbours | Exclude if a neighbour inside the aperture has more than 5% of the galaxy's flux |
| Large-galaxy flag (GALAXY) | Does not exclude, because it covers the large galaxies themselves |

**Still open:** a minimum S/N, to be set from the mock injection tests before any
survey galaxy is measured.

**Approved by the author on 25 Dec 2026 (UTC):** the true e of a mock is measured
with a Gaussian weight fixed at the galaxy's R_e. With fully adaptive moments, the
softened centre of a simulated spheroid made the "true" e up to 0.3 too low
while the pipeline's own value was right.

## Amendment A11: approved by the author, 25 Dec 2026 (UTC)

The preregistration did not state these choices. To be copied into the live
document:

> **A11. Halo mass, R_vir and distances for lambda_spin (approved 25 Dec
> 2026).** lambda_spin = R_e / R_vir uses the median stellar-to-halo mass
> relation of Behroozi et al. (2019), Appendix J, first row of the table of
> fits: observed stellar mass, all galaxies, centrals and satellites, intrahalo
> light excluded. The relation is evaluated at each galaxy's redshift and
> inverted to give halo mass from log M. A galaxy whose halo mass would fall
> outside the fitted range, log10(M_halo/M_sun) = 10.5 to 15, is excluded and
> counted. R_vir is the radius, in physical kpc, that encloses this mass at the
> virial overdensity of Bryan & Norman (1998), the definition used by the
> relation. Angular sizes and R_vir use the AbacusSummit c000 cosmology:
> H0 = 67.36 km/s/Mpc, Omega_m = 0.3152, flat. The survey and the mocks use the
> same code. Chosen on published values and made-up data, before any survey
> galaxy was measured.

At log M* = 9.5 to 11 and z = 0.06, the paper's 16 fits differ by up to about
0.25 dex in halo mass. To confirm on download: whether MASS_CG is linear or
already a logarithm, and which h it assumes.

The reproducibility manifest for Q_s is in
[CF-QS-REPRO-001](CF-QS-REPRO-001/MANIFEST.md). It covers software tests on
made-up data only.

## Still to build for B06

- Load IllustrisTNG galaxies and DR9 bricks into the injection code and run the
  registered recovery test.
- Place IllustrisTNG galaxies in g and z images too, and run the Galaxy Zoo DESI model
  on them. [Amendment A15](AMENDMENT_A15.md) needs its vote fractions to pick spirals.
- Get galaxy images from TNG100-1, TNG50-1 and EAGLE, build the Q_s mocks with each, and
  run the agreement check of [amendment A16](AMENDMENT_A16.md) before unblinding.
- Settle how many particles the fast mocks use. Q_s needs halos down to 10^11.5 solar masses.
- Run Q_s on the real mocks, once they exist and carry IllustrisTNG shapes.

## Injection recovery on made-up images

From `python scripts/injection_recovery.py` (about 4 minutes on 4 cores): 240
random Sersic galaxies at random places in simulated images with stars and
neighbours. This exercises the injection code. It is not the registered test,
and the S/N limit should not be set from it.

| Minimum S/N | Measured | e bias | R_e bias | c bias |
|---|---|---|---|---|
| none | 90/240 | -0.2% (scatter 4.5%) | -0.2% (scatter 3.8%) | +0.1% (scatter 3.2%) |
| 25 | 70/240 | -0.3% (scatter 0.9%) | -0.1% (scatter 1.8%) | +0.2% (scatter 1.8%) |
| 50 | 57/240 | -0.4% (scatter 0.6%) | -0.1% (scatter 1.4%) | +0.1% (scatter 1.1%) |
| 100 | 47/240 | -0.4% (scatter 0.6%) | -0.1% (scatter 1.0%) | +0.1% (scatter 0.9%) |
| 200 | 33/240 | -0.4% (scatter 0.5%) | -0.1% (scatter 0.7%) | +0.0% (scatter 0.8%) |

| Not measured because | Galaxies |
|---|---|
| truncated | 86 |
| masked | 45 |
| no_moments | 16 |
| no_profile | 3 |

"Truncated" is mostly galaxies within 150 pixels of the image edge. The made-up
image is 1500 pixels wide and has no neighbours to join.

## Simulated recovery

From `python scripts/shape_recovery.py`: 20 noise realizations per row, median
bias. Smooth Sersic galaxies on blank sky, not IllustrisTNG galaxies in DR9
images, so this is not the registered test.

| Profile | R_e (arcsec) | q | S/N | e bias | R_e bias | c bias | Excluded |
|---|---|---|---|---|---|---|---|
| disk | 1.0 | 0.95 | 200 | -3.9% | -0.2% | -0.1% | 0 |
| disk | 1.0 | 0.95 | 50 | +40.5% **over 5%** | +0.1% | +0.3% | 0 |
| disk | 1.0 | 0.8 | 200 | -0.4% | -0.1% | -0.6% | 0 |
| disk | 1.0 | 0.8 | 50 | +1.0% | -0.4% | -2.6% | 0 |
| disk | 1.0 | 0.5 | 200 | -0.4% | +0.1% | -1.1% | 0 |
| disk | 1.0 | 0.5 | 50 | -2.1% | +0.1% | +1.7% | 0 |
| disk | 1.0 | 0.25 | 200 | +0.0% | +0.1% | +0.6% | 0 |
| disk | 1.0 | 0.25 | 50 | +0.3% | -1.2% | +4.5% | 0 |
| disk | 2.0 | 0.95 | 200 | +3.1% | -0.6% | -0.2% | 0 |
| disk | 2.0 | 0.95 | 50 | +20.3% **over 5%** | +0.7% | +0.2% | 0 |
| disk | 2.0 | 0.8 | 200 | -0.4% | +0.4% | +0.6% | 0 |
| disk | 2.0 | 0.8 | 50 | +0.7% | +0.5% | +2.4% | 0 |
| disk | 2.0 | 0.5 | 200 | -0.4% | +0.3% | +0.4% | 0 |
| disk | 2.0 | 0.5 | 50 | -0.0% | -2.0% | -3.3% | 0 |
| disk | 2.0 | 0.25 | 200 | -0.1% | -0.6% | -1.0% | 0 |
| disk | 2.0 | 0.25 | 50 | -0.1% | -2.6% | -6.0% **over 5%** | 0 |
| disk | 3.0 | 0.95 | 200 | +0.7% | -0.1% | -0.4% | 0 |
| disk | 3.0 | 0.95 | 50 | +23.8% **over 5%** | -1.1% | -1.1% | 0 |
| disk | 3.0 | 0.8 | 200 | -1.3% | +0.3% | +0.1% | 0 |
| disk | 3.0 | 0.8 | 50 | +3.1% | +0.6% | +3.5% | 0 |
| disk | 3.0 | 0.5 | 200 | -0.0% | +0.5% | -0.1% | 0 |
| disk | 3.0 | 0.5 | 50 | +0.2% | +1.1% | +1.8% | 0 |
| disk | 3.0 | 0.25 | 200 | -0.1% | +0.5% | +0.8% | 0 |
| disk | 3.0 | 0.25 | 50 | -0.2% | -1.4% | -1.9% | 0 |
| disk | 5.0 | 0.95 | 200 | -1.5% | -0.1% | -0.0% | 0 |
| disk | 5.0 | 0.95 | 50 | +34.1% **over 5%** | +0.7% | -1.3% | 0 |
| disk | 5.0 | 0.8 | 200 | -0.2% | -0.3% | +0.9% | 0 |
| disk | 5.0 | 0.8 | 50 | +0.3% | -1.2% | -0.4% | 0 |
| disk | 5.0 | 0.5 | 200 | -0.2% | +0.7% | +0.4% | 0 |
| disk | 5.0 | 0.5 | 50 | +0.9% | +0.7% | +3.3% | 0 |
| disk | 5.0 | 0.25 | 200 | -0.0% | +0.7% | +0.5% | 0 |
| disk | 5.0 | 0.25 | 50 | +0.0% | -0.1% | -1.9% | 0 |
| spheroid | 1.0 | 0.95 | 200 | +17.7% **over 5%** | +0.2% | -4.9% | 0 |
| spheroid | 1.0 | 0.95 | 50 | +67.5% **over 5%** | -7.8% **over 5%** | -13.5% **over 5%** | 0 |
| spheroid | 1.0 | 0.8 | 200 | -0.6% | +2.7% | -3.0% | 0 |
| spheroid | 1.0 | 0.8 | 50 | +11.6% **over 5%** | -13.9% **over 5%** | -8.8% **over 5%** | 0 |
| spheroid | 1.0 | 0.5 | 200 | +0.1% | +0.6% | -4.5% | 0 |
| spheroid | 1.0 | 0.5 | 50 | -1.4% | -13.3% **over 5%** | -10.8% **over 5%** | 0 |
| spheroid | 1.0 | 0.25 | 200 | +1.0% | +1.8% | -4.6% | 0 |
| spheroid | 1.0 | 0.25 | 50 | -0.2% | -3.1% | -5.3% **over 5%** | unphysical 2/20 |
| spheroid | 2.0 | 0.95 | 200 | +7.0% **over 5%** | +0.3% | +0.2% | 0 |
| spheroid | 2.0 | 0.95 | 50 | +39.9% **over 5%** | -5.4% **over 5%** | -3.3% | 0 |
| spheroid | 2.0 | 0.8 | 200 | -2.4% | +0.6% | +1.0% | 0 |
| spheroid | 2.0 | 0.8 | 50 | -8.4% **over 5%** | +1.1% | -5.1% **over 5%** | 0 |
| spheroid | 2.0 | 0.5 | 200 | -0.8% | -0.6% | +1.1% | 0 |
| spheroid | 2.0 | 0.5 | 50 | -0.2% | -1.0% | +0.3% | 0 |
| spheroid | 2.0 | 0.25 | 200 | +0.4% | +0.1% | +0.3% | 0 |
| spheroid | 2.0 | 0.25 | 50 | +0.4% | -5.0% | -5.8% **over 5%** | 0 |
| spheroid | 3.0 | 0.95 | 200 | +9.5% **over 5%** | -2.5% | +0.1% | 0 |
| spheroid | 3.0 | 0.95 | 50 | +50.7% **over 5%** | -4.0% | -0.8% | 0 |
| spheroid | 3.0 | 0.8 | 200 | -1.8% | +0.3% | +0.4% | 0 |
| spheroid | 3.0 | 0.8 | 50 | +0.2% | -2.9% | -1.5% | 0 |
| spheroid | 3.0 | 0.5 | 200 | -1.0% | -1.3% | -0.4% | 0 |
| spheroid | 3.0 | 0.5 | 50 | -0.2% | +3.1% | -5.9% **over 5%** | 0 |
| spheroid | 3.0 | 0.25 | 200 | -0.1% | +0.3% | -0.2% | 0 |
| spheroid | 3.0 | 0.25 | 50 | -0.1% | -1.9% | -2.9% | 0 |
| spheroid | 5.0 | 0.95 | 200 | -0.6% | +0.4% | -0.1% | 0 |
| spheroid | 5.0 | 0.95 | 50 | +47.3% **over 5%** | +4.7% | +2.6% | no_profile 1/20 |
| spheroid | 5.0 | 0.8 | 200 | -1.5% | +1.3% | -0.5% | 0 |
| spheroid | 5.0 | 0.8 | 50 | +1.8% | +0.5% | -4.0% | 0 |
| spheroid | 5.0 | 0.5 | 200 | -0.9% | -2.8% | -0.9% | 0 |
| spheroid | 5.0 | 0.5 | 50 | -1.7% | -6.1% **over 5%** | -2.2% | 0 |
| spheroid | 5.0 | 0.25 | 200 | -0.1% | +1.9% | +0.2% | 0 |
| spheroid | 5.0 | 0.25 | 50 | -0.4% | +9.5% **over 5%** | -4.1% | no_profile 2/20 |
