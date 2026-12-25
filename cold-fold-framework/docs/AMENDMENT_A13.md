# Amendment A13: halo masses of centrals and satellites in the mocks

Approved by the author ("Approve A13"), 25 Dec 2026 (UTC). To be copied into the live preregistration. The code is `draw_satellites` in `cold_fold_signatures/mock_masses.py`. No real mock or survey galaxy has been used.

## Amendment text

**A13. Halo masses of central and satellite mock galaxies for Q_s (approved 25 Dec 2026).** A11 and A12 need each mock galaxy's own peak halo mass.

- *Centrals:* the virial mass of the host halo, at the Bryan & Norman (1998) overdensity.
- *Satellites:* never the host's mass. The halo occupation model fixes how many satellites a host has. Each satellite's peak mass is drawn at random, given the host's virial mass M_host, from the subhalo peak-mass function of Rodríguez-Puebla et al. (2016). The mean number of subhalos with peak mass above mu M_host is proportional to

  (mu / 0.042)^(-0.749) exp[-(mu / 0.199)^1.088],

  for mu up to 1 and peak masses of at least 10^10.5 M_sun.
- *Selection:* a satellite's peak mass and its A12 offset are drawn together. They are redrawn until the satellite passes the same sample selection as the other mock galaxies, so that the number set by the occupation model is kept. After 1,000 failed draws the satellite is dropped and counted.
- *Independence:* satellites in the same host are drawn independently, and the draw does not depend on position within the host.

All draws are seeded for each mock from master seed 20261203. The same rule applies to the boxes-only fallback, and to the main, low and high scatter models of A12. No survey statistic had been computed when this was chosen.

## Why this choice

- **It matches A11.** The formula was fitted to Bolshoi-Planck and its sister simulations. The A11 relation was built on Bolshoi-Planck, with the same virial definition and the same peak mass. The two papers share an author.
- **It leaves the occupation model alone.** The formula is used only for how satellite masses are spread, not for how many satellites there are.

## What it does to Q_s

Computed on made-up galaxies only, by `scripts/satellite_masses.py`, with the main A12 scatter. The first value is for the fixed mass limit, the second for the limit that rises with distance. These values carry a random error of a few thousandths. "Like centrals" spreads satellite masses as central masses are spread.

### Survey with 45% satellites that follow A13

| Satellite mass in the mocks | Share | Shift of centrals (dex) | Q_s, no signal | Q_s, signal of 1.10 |
|---|---|---|---|---|
| own peak mass | 45% | 0 | 1.000 / 1.000 | 1.094 / 1.096 |
| own peak mass | 25% | 0 | 1.011 / 1.002 | 1.107 / 1.099 |
| like centrals | 45% | 0 | 1.021 / 1.010 | 1.119 / 1.108 |
| host mass | 45% | 0 | 1.193 / 1.162 | 1.322 / 1.287 |

### Survey with 25% satellites that follow A13

| Satellite mass in the mocks | Share | Shift of centrals (dex) | Q_s, no signal | Q_s, signal of 1.10 |
|---|---|---|---|---|
| own peak mass | 25% | 0 | 1.001 / 0.997 | 1.094 / 1.093 |
| own peak mass | 15% | 0 | 1.005 / 1.002 | 1.100 / 1.098 |
| own peak mass | 35% | 0 | 0.995 / 0.998 | 1.087 / 1.093 |
| own peak mass | 25% | 0.05 | 1.001 / 1.000 | 1.095 / 1.096 |
| host mass | 25% | 0 | 1.133 / 1.116 | 1.252 / 1.233 |

- Giving satellites their host's mass would fake a signal larger than the registered 1.10. A13 rules it out.
- Among the other choices, including an earlier test of the mass-at-infall formula, Q_s moves by about 0.02 or less, so the exact formula matters little.

## Why the formula must not set the number of satellites

With the main A12 scatter, the formula alone makes about 20% of galaxies satellites (16 to 23%, depending on stellar mass). DESI DR1 clustering and lensing give 41 to 48% for log M* of about 9.5 to 11.1, and less above that (Shao et al. 2026, Table 3, converted to solar masses). So A13 takes only the spread of masses from the formula. The number comes from the occupation model, tuned to the survey.

## Weak points

1. **The fast mocks measure friends-of-friends masses.** They must be converted to virial masses first. A13 does not say how; [amendment A14](AMENDMENT_A14.md) does. The 0.05 dex test above suggests that a small constant error matters little.
2. **A central's peak mass can exceed its present mass.** A13 ignores the difference.
3. **Some subhalos in the formula host no visible galaxy,** because the galaxy has merged or been destroyed. A13 assumes that this does not depend on mass. The mismatch in numbers above also suggests that satellites may not follow the same mass relation as centrals. A11 and A12 use one relation for both.
4. **The selection step needs a rule for a mock galaxy's brightness.** The survey's limit is in magnitude, but A11 to A13 give only mass. [Amendment A14](AMENDMENT_A14.md) adds that rule.
5. **Real satellites of one host are not independent,** and position within the host is related to mass. This can affect the spread of Q_s between mocks, which this test did not measure.
6. **The formula was fitted at Omega_m = 0.307, h = 0.678,** not at the AbacusSummit values.

## Sources

- Rodríguez-Puebla et al. 2016, MNRAS 462, 893, arXiv:1602.04813: the cumulative number of subhalos per host, with the peak-mass parameters a = -0.749, b = 1.088, mu_1 = 0.042, mu_cut = 0.199. Its normalisation with host mass is not used.
- Shao et al. 2026, arXiv:2609.04351, Table 3: satellite shares in DESI DR1.
