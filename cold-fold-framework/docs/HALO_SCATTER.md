# Halo mass scatter and Q_s (gate G02)

Q_s gives each galaxy the halo mass at which the median stellar-to-halo relation
equals its stellar mass. Real galaxies scatter around that relation. This study
measures what the scatter does to Q_s.

Every galaxy here, the "survey" ones included, is made up. No survey data and no
real mocks were used. Gate G02 stays NOT EVALUATED.

## Computed results

- **Equal scatter in the mocks and the survey is safe.** Q_s stays at 1.000 with no
  signal, and a real 1.10 reads 1.092 or higher.
- **More scatter in the mocks than in the survey fakes a signal.** With 0.2 dex in
  the mocks and 0.1 in the survey, Q_s reads 1.046 (mass limit) or 1.018
  (distance-dependent limit). With 10,000 galaxies that is a false alarm 99% or 33%
  of the time at p < 0.01.
- **Less scatter in the mocks hides a signal.** With none in the mocks and 0.2 dex in
  the survey, a real 1.10 reads 1.020 or 1.069.
- **Inferred halo masses of massive galaxies are too high.** At 0.2 dex, the median
  excess is 0.31 dex for log M* 11 to 11.3.

## Proposed interpretation

The mocks need a scatter that matches the survey's, including the measurement error
in stellar mass. The preregistration did not state a value;
[amendment A12](AMENDMENT_A12.md), approved after this study, now does. The mismatch, not the
size of the scatter, is what matters most.

## Check on the false-alarm rate

One equal-scatter cell reads 2.8% where 1% is expected (0.3 dex, 10,000 galaxies,
mass limit). Repeating it with 18 independent seeds gave 1.17% ± 0.15%, with single
runs from 0.2% to 2.8%, so that cell is within the run-to-run spread. Read single
rates in the tables as uncertain by about that much when they are near 1%.

## Assumptions

- Halo masses follow a fit to the Tinker et al. 2008 mass function at z = 0.06.
- Scatter is log-normal in stellar mass and the same at every halo mass. The values
  from 0 to 0.3 dex are test values, not measurements.
- Sizes, e and c are simple made-up distributions, independent of mass.
- The two selections are illustrations, not the survey's selection.
- Galaxies are independent, so large-scale structure is not included and real
  false-alarm rates will differ.
- 300 reference and 1,000 calibration mocks were used, not the registered 5,000 each.
- p < 0.01 is for illustration.

Reproduce from `cold-fold-framework/` with `python scripts/halo_scatter.py`. It takes
about a minute.

## Selection: mass limit

Made-up galaxies per scatter value: 893,082 or more.

Inferred minus true log halo mass: median ± half the central 68% range.

| Scatter (dex) | log M* 10 to 10.5 | log M* 10.5 to 11 | log M* 11 to 11.3 | log M* 11.3 to 12 |
|---|---|---|---|---|
| 0 | +0.00 ± 0.00 | +0.00 ± 0.00 | +0.00 ± 0.00 | +0.00 ± 0.00 |
| 0.1 | +0.00 ± 0.07 | +0.03 ± 0.15 | +0.09 ± 0.19 | +0.10 ± 0.19 |
| 0.2 | +0.01 ± 0.15 | +0.09 ± 0.26 | +0.31 ± 0.36 | +0.38 ± 0.37 |
| 0.3 | +0.04 ± 0.22 | +0.17 ± 0.34 | +0.54 ± 0.44 | +0.76 ± 0.51 |

Q_s with no real signal, if galaxy size follows halo mass.

| Scatter (dex) | survey 0 | survey 0.1 | survey 0.2 | survey 0.3 |
|---|---|---|---|---|
| mocks 0 | 1.000 | 0.981 | 0.934 | 0.871 |
| mocks 0.1 | 1.019 | 1.000 | 0.954 | 0.890 |
| mocks 0.2 | 1.065 | 1.046 | 1.000 | 0.936 |
| mocks 0.3 | 1.129 | 1.110 | 1.064 | 1.000 |

Q_s with no real signal, if galaxy size follows stellar mass.

| Scatter (dex) | survey 0 | survey 0.1 | survey 0.2 | survey 0.3 |
|---|---|---|---|---|
| mocks 0 | 1.000 | 0.989 | 0.964 | 0.921 |
| mocks 0.1 | 1.010 | 1.000 | 0.975 | 0.932 |
| mocks 0.2 | 1.033 | 1.023 | 1.000 | 0.959 |
| mocks 0.3 | 1.070 | 1.060 | 1.039 | 1.000 |

False alarms at p < 0.01 with 1,000 galaxies, size following halo mass.

| Scatter (dex) | survey 0 | survey 0.1 | survey 0.2 | survey 0.3 |
|---|---|---|---|---|
| mocks 0 | 1.0% | 0.0% | 0.0% | 0.0% |
| mocks 0.1 | 4.2% | 0.6% | 0.0% | 0.0% |
| mocks 0.2 | 42.4% | 18.2% | 0.4% | 0.0% |
| mocks 0.3 | 97.2% | 87.0% | 39.8% | 1.0% |

False alarms at p < 0.01 with 10,000 galaxies, size following halo mass.

| Scatter (dex) | survey 0 | survey 0.1 | survey 0.2 | survey 0.3 |
|---|---|---|---|---|
| mocks 0 | 1.2% | 0.0% | 0.0% | 0.0% |
| mocks 0.1 | 50.2% | 1.0% | 0.0% | 0.0% |
| mocks 0.2 | 100.0% | 99.2% | 1.0% | 0.0% |
| mocks 0.3 | 100.0% | 100.0% | 100.0% | 2.8% |

Q_s with a real signal of 1.10. The detection rates are for equal scatter.

| Survey scatter (dex) | Mocks with equal scatter | Mocks with no scatter | Detected, 1,000 galaxies | Detected, 10,000 galaxies |
|---|---|---|---|---|
| 0 | 1.100 | 1.100 | 89% | 100% |
| 0.1 | 1.099 | 1.076 | 83% | 100% |
| 0.2 | 1.095 | 1.020 | 78% | 100% |
| 0.3 | 1.092 | 0.945 | 72% | 100% |

## Selection: distance-dependent limit

Made-up galaxies per scatter value: 2,197,321 or more.

Inferred minus true log halo mass: median ± half the central 68% range.

| Scatter (dex) | log M* 10 to 10.5 | log M* 10.5 to 11 | log M* 11 to 11.3 | log M* 11.3 to 12 |
|---|---|---|---|---|
| 0 | +0.00 ± 0.00 | +0.00 ± 0.00 | +0.00 ± 0.00 | +0.00 ± 0.00 |
| 0.1 | +0.00 ± 0.07 | +0.03 ± 0.15 | +0.09 ± 0.19 | +0.10 ± 0.19 |
| 0.2 | +0.01 ± 0.15 | +0.09 ± 0.26 | +0.31 ± 0.36 | +0.37 ± 0.37 |
| 0.3 | +0.04 ± 0.22 | +0.18 ± 0.34 | +0.54 ± 0.44 | +0.75 ± 0.51 |

Q_s with no real signal, if galaxy size follows halo mass.

| Scatter (dex) | survey 0 | survey 0.1 | survey 0.2 | survey 0.3 |
|---|---|---|---|---|
| mocks 0 | 1.000 | 0.993 | 0.975 | 0.949 |
| mocks 0.1 | 1.007 | 1.000 | 0.982 | 0.956 |
| mocks 0.2 | 1.025 | 1.018 | 1.000 | 0.974 |
| mocks 0.3 | 1.051 | 1.044 | 1.026 | 1.000 |

Q_s with no real signal, if galaxy size follows stellar mass.

| Scatter (dex) | survey 0 | survey 0.1 | survey 0.2 | survey 0.3 |
|---|---|---|---|---|
| mocks 0 | 1.000 | 0.997 | 0.990 | 0.979 |
| mocks 0.1 | 1.003 | 1.000 | 0.993 | 0.982 |
| mocks 0.2 | 1.010 | 1.007 | 1.000 | 0.989 |
| mocks 0.3 | 1.020 | 1.018 | 1.011 | 1.000 |

False alarms at p < 0.01 with 1,000 galaxies, size following halo mass.

| Scatter (dex) | survey 0 | survey 0.1 | survey 0.2 | survey 0.3 |
|---|---|---|---|---|
| mocks 0 | 0.4% | 0.8% | 0.0% | 0.0% |
| mocks 0.1 | 1.6% | 1.8% | 0.0% | 0.0% |
| mocks 0.2 | 7.4% | 6.2% | 0.8% | 0.0% |
| mocks 0.3 | 18.8% | 12.8% | 3.6% | 0.8% |

False alarms at p < 0.01 with 10,000 galaxies, size following halo mass.

| Scatter (dex) | survey 0 | survey 0.1 | survey 0.2 | survey 0.3 |
|---|---|---|---|---|
| mocks 0 | 1.4% | 0.4% | 0.0% | 0.0% |
| mocks 0.1 | 6.0% | 0.8% | 0.0% | 0.0% |
| mocks 0.2 | 65.4% | 32.6% | 1.6% | 0.0% |
| mocks 0.3 | 99.8% | 99.2% | 63.4% | 0.8% |

Q_s with a real signal of 1.10. The detection rates are for equal scatter.

| Survey scatter (dex) | Mocks with equal scatter | Mocks with no scatter | Detected, 1,000 galaxies | Detected, 10,000 galaxies |
|---|---|---|---|---|
| 0 | 1.100 | 1.100 | 87% | 100% |
| 0.1 | 1.099 | 1.091 | 88% | 100% |
| 0.2 | 1.097 | 1.069 | 85% | 100% |
| 0.3 | 1.095 | 1.037 | 74% | 100% |

