# Amendment A12: halo-mass scatter in the mocks

Approved by the author ("Approve A12"), 25 Dec 2026 (UTC). To be copied into the live preregistration. The code is `cold_fold_signatures/mock_masses.py`. No real mock or survey galaxy has been used.

## Amendment text

**A12. Halo-mass scatter in the mocks for Q_s (approved 25 Dec 2026).** Each mock galaxy's log stellar mass is the A11 median relation at its true halo mass and redshift, plus one Gaussian random offset. The offset's width is the quadrature sum of two parts:

1. *Intrinsic scatter:* the z = 0 "All Galaxies" curve of Behroozi et al. (2019), in the left panel of their figure on stellar-mass scatter at fixed peak halo mass. It is interpolated linearly in log halo mass from the table below, and held constant above the last point.
2. *Measurement error in stellar mass:* 0.070 + 0.071 z dex, the best fit of the same paper (0.074 dex at z = 0.06).

| log10(M_halo/M_sun) | 10.5 | 11.1 | 11.5 | 11.9 | 12.3 | 12.9 | 13.5 | 14.1 | 14.5 |
|---|---|---|---|---|---|---|---|---|---|
| Intrinsic scatter (dex) | 0.33 | 0.30 | 0.29 | 0.26 | 0.23 | 0.22 | 0.21 | 0.21 | 0.17 |

IllustrisTNG galaxies are matched on this stellar mass and the true halo mass. R_vir is then inferred from the stellar mass by inverting the median relation, exactly as for the survey. The offsets are seeded for each mock from master seed 20261203.

*Robustness condition.* Q_s is computed again with two other scatter models, using the same mocks and random numbers:

- **Low:** 0.17 dex above log M_halo = 12.20, rising linearly to 0.68 dex at 10.67 and continuing at that slope below it (Shao et al. 2026, DESI DR1 central galaxies), with no added measurement error.
- **High:** the intrinsic curve above with a measurement error of 0.16 dex (Zou et al. 2024, DESI against COSMOS masses).

The registered Q_s test uses the main model. A positive Q_s result is claimed only if the test also passes with the low model. Results from all three are reported. The scatter is never tuned to the survey's Q_s, log M spread, e, R_e or c. No survey statistic had been computed when this was chosen.

## Why these choices

- **Main model.** It comes from the same paper and the same population (centrals and satellites) as A11, so the relation and its scatter are consistent.
- **Low model as a condition.** Q_s is tested in the upper tail. Too much scatter in the mocks fakes a signal; too little can only hide one. Passing with the low model guards against the fake.
- **High model reported only.** If the survey really has this much scatter, the main model understates Q_s, which is the safe direction.

## What it does to Q_s

Computed on made-up galaxies only, by `scripts/halo_scatter_models.py`.

### Selection: mass limit

| Mocks use | Survey has | Q_s, no signal | Q_s, signal of 1.10 |
|---|---|---|---|
| main | main | 1.000 | 1.094 |
| main | low | 1.056 | 1.159 |
| main | high | 0.977 | 1.066 |
| low | main | 0.946 | 1.031 |
| low | low | 1.002 | 1.096 |
| low | high | 0.923 | 1.004 |
| high | main | 1.023 | 1.120 |
| high | low | 1.079 | 1.185 |
| high | high | 1.000 | 1.092 |

### Selection: distance-dependent limit

| Mocks use | Survey has | Q_s, no signal | Q_s, signal of 1.10 |
|---|---|---|---|
| main | main | 1.001 | 1.097 |
| main | low | 1.045 | 1.146 |
| main | high | 0.990 | 1.083 |
| low | main | 0.956 | 1.046 |
| low | low | 0.999 | 1.094 |
| low | high | 0.944 | 1.032 |
| high | main | 1.010 | 1.108 |
| high | low | 1.054 | 1.156 |
| high | high | 0.999 | 1.094 |

- Without the condition, the main model could show a false excess of about 4 to 6% if the survey's scatter follows the low model.
- The condition has a cost. If the main model is right, a real 1.10 reads only about 1.03 to 1.05 with the low model. It then needs a larger sample to pass, and falls below the registered smallest effect of 1.10.

## Weak points

1. **The sources disagree.** The DESI value of 0.17 dex was fitted with a prior of 0.20 ± 0.02, so it is not fully independent. Its authors call their constraint on the scatter "relatively weak". It covers central galaxies only.
2. **The 0.16 dex is a rough error estimate.** It comes from early DESI data in the COSMOS field, not nearby spirals, and it includes COSMOS's own error. The catalogue has an error column, MASSERR_CG, which A12 does not use.
3. **Whether the published curve already includes measurement error is not stated in its caption.** A12 assumes it does not. If it does, the effect on Q_s is under 0.01.
4. **The curve was read from the figure's vector data,** not from a published table. It is for z = 0 and is applied at 0.02 to 0.10.
5. **Satellites are unresolved.** The paper's relation uses each galaxy's own peak halo mass. The fast mocks have friends-of-friends halos and place satellites by halo occupation, so a rule is needed for a satellite's own peak mass. A12 does not settle this.
6. **Scatter is treated as pure chance.** Any link with halo age or environment is ignored.

## Sources

- Behroozi et al. 2019, MNRAS 488, 3143: scatter figure, and the best-fit measurement error in the appendix.
- Shao et al. 2026, arXiv:2609.04351: Table 4 and Eq. 34. Masses converted from M_sun/h with h = 0.6736 (12.03 becomes 12.20 and 10.5 becomes 10.67).
- Zou et al. 2024, arXiv:2312.00300: comparison of DESI and COSMOS stellar masses.

## Details the text leaves open

- Below log M_halo = 10.5 the code holds the main intrinsic scatter at 0.33 dex.
- A satellite needs its own peak halo mass. [Amendment A13](AMENDMENT_A13.md) gives it one.
