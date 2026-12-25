# Shape pipeline (blocker B06): what exists and what is open

**Status: first part of B06. Not frozen, not complete.** It does not supply the
commit hash for B07. No survey data were used.

## What exists

`cold_fold_signatures/shapes.py` measures one postage stamp, following
prereg amendment A1 (18 Dec 2026):

| Feature | Measurement |
|---|---|
| e = sqrt(1 - q^2) | PSF-corrected adaptive moments (GalSim HSM, re-Gaussianization) |
| R_e | r50, the radius enclosing 50% of the light, as observed |
| c | r90 / r50, as observed |

Every galaxy gets a status. Excluded galaxies return no values and state why:
masked, truncated, no_moments, unresolved or unphysical.

`e_err` is the scatter of e when noise of the image's own level is added again.
GalSim's own error estimate was 1.3 to 4.5 times too small in simulations.

Install and test:

```bash
pip install -r requirements.txt -r requirements-test.txt -r requirements-governance.txt -r requirements-shapes.txt
python -m pytest -q tests/test_shapes.py
```

## Finding: R_e and c do not meet the 5% recovery rule for small galaxies

The prereg requires injection recovery of e, c and R_e with median bias within
5%. It corrects e for the PSF, but not R_e or c, so blur enlarges R_e and
lowers c. In the simulations below (PSF FWHM 1.2 arcsec):

- **e** is within 5% except for near-round galaxies (q = 0.95, and some
  spheroids at q = 0.8), where noise pushes e up from near zero.
- **R_e** is over 5% in nearly every case at R_e of 3 arcsec or less.
- **c** is over 5% for most small galaxies and spheroids.

If the real injection test behaves the same way, H3 (Q_s) becomes
"Not evaluable" under the prereg's own rule.

## Decisions for the author

1. **R_e and c:** correct them for the PSF too (an amendment), cut small
   galaxies, or restate the rule against blurred truth?
2. **Total light:** the prereg does not define it. Proposed: light inside two
   Petrosian radii, circular apertures, threshold 0.2 (the SDSS definition).
3. **Size cut:** the prereg requires one but gives no value. Proposed: HSM
   resolution factor of at least 1/3.

## Still to build for B06

- Read DR9 r-band images, weights, masks and PSFs.
- Inject IllustrisTNG galaxies into DR9 images and run the registered recovery test.
- Combine with log M and R_vir into the Q_s features, and run on mocks.

## Simulated recovery

From `python scripts/shape_recovery.py`: 20 noise realizations per row, median
bias. Smooth Sersic galaxies on blank sky, not IllustrisTNG galaxies in DR9
images, so this is not the registered test.

| Profile | R_e (arcsec) | q | S/N | e bias | R_e bias | c bias | Excluded |
|---|---|---|---|---|---|---|---|
| disk | 1.0 | 0.95 | 200 | -3.9% | +34.7% **over 5%** | -7.2% **over 5%** | 0 |
| disk | 1.0 | 0.95 | 50 | +40.5% **over 5%** | +37.1% **over 5%** | -5.8% **over 5%** | 0 |
| disk | 1.0 | 0.8 | 200 | -0.4% | +34.4% **over 5%** | -7.9% **over 5%** | 0 |
| disk | 1.0 | 0.8 | 50 | +1.0% | +33.8% **over 5%** | -9.6% **over 5%** | 0 |
| disk | 1.0 | 0.5 | 200 | -0.4% | +34.5% **over 5%** | -9.1% **over 5%** | 0 |
| disk | 1.0 | 0.5 | 50 | -2.1% | +35.0% **over 5%** | -10.7% **over 5%** | 0 |
| disk | 1.0 | 0.25 | 200 | +0.0% | +30.2% **over 5%** | -11.3% **over 5%** | 0 |
| disk | 1.0 | 0.25 | 50 | +0.3% | +31.7% **over 5%** | -9.7% **over 5%** | 0 |
| disk | 2.0 | 0.95 | 200 | +3.1% | +11.5% **over 5%** | -4.9% | 0 |
| disk | 2.0 | 0.95 | 50 | +20.3% **over 5%** | +10.9% **over 5%** | -2.6% | 0 |
| disk | 2.0 | 0.8 | 200 | -0.4% | +12.3% **over 5%** | -4.2% | 0 |
| disk | 2.0 | 0.8 | 50 | +0.7% | +12.0% **over 5%** | -0.8% | 0 |
| disk | 2.0 | 0.5 | 200 | -0.4% | +12.3% **over 5%** | -3.8% | 0 |
| disk | 2.0 | 0.5 | 50 | -0.0% | +8.4% **over 5%** | -6.7% **over 5%** | 0 |
| disk | 2.0 | 0.25 | 200 | -0.1% | +9.4% **over 5%** | -5.7% **over 5%** | 0 |
| disk | 2.0 | 0.25 | 50 | -0.1% | +5.9% **over 5%** | -8.5% **over 5%** | 0 |
| disk | 3.0 | 0.95 | 200 | +0.7% | +5.9% **over 5%** | -2.6% | 0 |
| disk | 3.0 | 0.95 | 50 | +23.8% **over 5%** | +5.8% **over 5%** | -6.0% **over 5%** | 0 |
| disk | 3.0 | 0.8 | 200 | -1.3% | +6.4% **over 5%** | -2.3% | 0 |
| disk | 3.0 | 0.8 | 50 | +3.1% | +6.1% **over 5%** | +0.9% | 0 |
| disk | 3.0 | 0.5 | 200 | -0.0% | +6.3% **over 5%** | -2.5% | 0 |
| disk | 3.0 | 0.5 | 50 | +0.2% | +5.8% **over 5%** | -0.7% | 0 |
| disk | 3.0 | 0.25 | 200 | -0.1% | +5.5% **over 5%** | -2.2% | 0 |
| disk | 3.0 | 0.25 | 50 | -0.2% | +3.2% | -5.4% **over 5%** | 0 |
| disk | 5.0 | 0.95 | 200 | -1.5% | +2.0% | -1.3% | 0 |
| disk | 5.0 | 0.95 | 50 | +34.1% **over 5%** | +2.3% | -2.0% | 0 |
| disk | 5.0 | 0.8 | 200 | -0.2% | +2.1% | -0.8% | 0 |
| disk | 5.0 | 0.8 | 50 | +0.3% | -0.2% | -4.4% | 0 |
| disk | 5.0 | 0.5 | 200 | -0.2% | +2.8% | -1.1% | 0 |
| disk | 5.0 | 0.5 | 50 | +0.9% | +3.0% | -3.3% | 0 |
| disk | 5.0 | 0.25 | 200 | -0.0% | +2.5% | -1.1% | 0 |
| disk | 5.0 | 0.25 | 50 | +0.0% | -0.8% | -2.8% | 0 |
| spheroid | 1.0 | 0.95 | 200 | +17.7% **over 5%** | +81.7% **over 5%** | -17.7% **over 5%** | 0 |
| spheroid | 1.0 | 0.95 | 50 | +67.5% **over 5%** | +76.6% **over 5%** | -16.9% **over 5%** | 0 |
| spheroid | 1.0 | 0.8 | 200 | -0.6% | +82.9% **over 5%** | -17.4% **over 5%** | 0 |
| spheroid | 1.0 | 0.8 | 50 | +11.6% **over 5%** | +82.3% **over 5%** | -21.4% **over 5%** | 0 |
| spheroid | 1.0 | 0.5 | 200 | +0.1% | +79.4% **over 5%** | -17.1% **over 5%** | 0 |
| spheroid | 1.0 | 0.5 | 50 | -1.4% | +79.7% **over 5%** | -18.6% **over 5%** | 0 |
| spheroid | 1.0 | 0.25 | 200 | +1.0% | +71.5% **over 5%** | -16.3% **over 5%** | 0 |
| spheroid | 1.0 | 0.25 | 50 | -0.2% | +71.9% **over 5%** | -14.1% **over 5%** | unphysical 2/20 |
| spheroid | 2.0 | 0.95 | 200 | +7.0% **over 5%** | +33.1% **over 5%** | -11.4% **over 5%** | 0 |
| spheroid | 2.0 | 0.95 | 50 | +39.9% **over 5%** | +29.2% **over 5%** | -14.3% **over 5%** | 0 |
| spheroid | 2.0 | 0.8 | 200 | -2.4% | +33.6% **over 5%** | -9.7% **over 5%** | 0 |
| spheroid | 2.0 | 0.8 | 50 | -8.4% **over 5%** | +30.1% **over 5%** | -16.1% **over 5%** | 0 |
| spheroid | 2.0 | 0.5 | 200 | -0.8% | +30.6% **over 5%** | -10.1% **over 5%** | 0 |
| spheroid | 2.0 | 0.5 | 50 | -0.2% | +30.2% **over 5%** | -10.5% **over 5%** | 0 |
| spheroid | 2.0 | 0.25 | 200 | +0.4% | +27.7% **over 5%** | -8.2% **over 5%** | 0 |
| spheroid | 2.0 | 0.25 | 50 | +0.4% | +18.9% **over 5%** | -12.8% **over 5%** | 0 |
| spheroid | 3.0 | 0.95 | 200 | +9.5% **over 5%** | +15.2% **over 5%** | -6.5% **over 5%** | 0 |
| spheroid | 3.0 | 0.95 | 50 | +50.7% **over 5%** | +12.3% **over 5%** | -7.0% **over 5%** | 0 |
| spheroid | 3.0 | 0.8 | 200 | -1.8% | +16.6% **over 5%** | -6.5% **over 5%** | 0 |
| spheroid | 3.0 | 0.8 | 50 | +0.2% | +14.4% **over 5%** | -9.9% **over 5%** | 0 |
| spheroid | 3.0 | 0.5 | 200 | -1.0% | +14.5% **over 5%** | -6.4% **over 5%** | 0 |
| spheroid | 3.0 | 0.5 | 50 | -0.2% | +15.3% **over 5%** | -10.8% **over 5%** | 0 |
| spheroid | 3.0 | 0.25 | 200 | -0.1% | +13.6% **over 5%** | -5.9% **over 5%** | 0 |
| spheroid | 3.0 | 0.25 | 50 | -0.1% | +6.8% **over 5%** | -10.9% **over 5%** | 0 |
| spheroid | 5.0 | 0.95 | 200 | -0.6% | +6.8% **over 5%** | -2.7% | 0 |
| spheroid | 5.0 | 0.95 | 50 | +45.6% **over 5%** | +5.5% **over 5%** | -2.8% | 0 |
| spheroid | 5.0 | 0.8 | 200 | -1.5% | +7.5% **over 5%** | -3.6% | 0 |
| spheroid | 5.0 | 0.8 | 50 | +1.8% | +1.0% | -7.4% **over 5%** | 0 |
| spheroid | 5.0 | 0.5 | 200 | -0.9% | +3.2% | -3.3% | 0 |
| spheroid | 5.0 | 0.5 | 50 | -1.7% | -6.2% **over 5%** | -5.3% **over 5%** | 0 |
| spheroid | 5.0 | 0.25 | 200 | -0.1% | +7.4% **over 5%** | -1.8% | 0 |
| spheroid | 5.0 | 0.25 | 50 | -0.3% | +6.7% **over 5%** | -8.1% **over 5%** | 0 |
