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
- **Catalogue use:** positions, star/galaxy type and flux only. No shapes.

Install and test:

```bash
pip install -r requirements.txt -r requirements-test.txt -r requirements-governance.txt -r requirements-shapes.txt
python -m pytest -q tests/test_shapes.py tests/test_dr9.py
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

## Still to build for B06

- Galaxies near a brick edge: neighbouring bricks overlap by only about 130
  pixels, so a large galaxy there is excluded as truncated until bricks are
  joined.
- Inject IllustrisTNG galaxies into DR9 images and run the registered recovery test.
- Combine with log M and R_vir into the Q_s features, and run on mocks.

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
