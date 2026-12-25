# Amendment A15: spiral selection for Q_s

Approved by the author ("Approve A15"), 25 Dec 2026 (UTC). To be copied into the live preregistration. The code is `cold_fold_signatures/spirals.py`. No real mock, IllustrisTNG or survey galaxy has been used.

## Amendment text

**A15. Spiral selection for Q_s (approved 25 Dec 2026).** The survey sample holds only spirals, so the mocks must too.

- *Definition, survey:* a galaxy is a spiral if its Galaxy Zoo DESI vote fractions are all at least these values: featured or disk 0.430, not edge-on 0.715, spiral arms 0.619. These are the Galaxy Zoo 2 cutoffs (Willett et al. 2013, Table 3).
- *Definition, mocks:* the same cutoffs, applied to vote fractions from the released Galaxy Zoo DESI model. The model is run on the TNG100-1 galaxies after they are placed in Legacy Surveys g, r and z images, prepared the same way as in Galaxy Zoo DESI.
- *Model check first:* on 1,000 random catalogue galaxies outside 0.02 <= z < 0.10, the model must reproduce the catalogue. The median absolute difference must be at most 0.05 for each of the three fractions. If it fails, Q_s is Not evaluable.
- *Which mock galaxies are kept:* the A14 match is still made with all TNG galaxies. A mock galaxy is kept if its own counterpart is a spiral.
- *Too many spirals:* the spiral share is compared with the survey's in bins of 0.25 mag in absolute r magnitude and in the four redshift bins. Where the mocks have a larger share, the excess is removed at random. Where they have a smaller share, nothing is added, and the shortfall is reported.
- *What the survey share uses:* only counts, magnitudes, redshifts and vote fractions. Stellar masses, e, R_e, c, H, B and Q_s are not used.
- *Scope:* A15 applies to Q_s only.

Random removals are seeded for each mock from master seed 20261203. No survey statistic had been computed when this was chosen.

## Why this is needed

The preregistration says "spiral classifications" but gives no vote cutoff, and gives no spiral rule for the Q_s mocks.

IllustrisTNG is known to have too many massive spirals: about 50%, against about 20% observed, above 10^11 M_sun (Huertas-Company et al. 2019).

## What it does to Q_s

Computed on made-up galaxies only, above the 10^10 M_sun floor, by `scripts/spiral_selection.py`. The made-up spirals are flatter, larger and less concentrated than the other types. Those differences and the observed spiral shares were chosen, not measured. **The size of each effect depends on them.**

Means of 12 repeats. The largest standard error is 0.002.

| Mocks use | Q_s, no signal | Q_s, signal of 1.10 |
|---|---|---|
| All galaxy types | 1.155 | 1.267 |
| TNG spirals, no removal | 1.046 | 1.149 |
| A15 | 1.017 | 1.115 |
| A15, TNG with too few low-mass spirals | 1.019 | 1.117 |
| A15, 0.25 mag too faint | 1.020 | 1.119 |
| A15, 0.25 mag too bright | 1.014 | 1.110 |
| A15, spirals no brighter than others | 1.040 | 1.142 |
| A15, 10% wrong in both | 0.999 | 1.094 |
| A15, 10% wrong in mocks, 5% in survey | 1.052 | 1.152 |
| A15, 0% wrong in mocks, 5% in survey | 0.922 | 1.013 |
| A15, spirals vary 5% more in c | 1.040 | 1.139 |
| A15, spirals vary 10% more in c | 1.062 | 1.162 |

- **Mocks with all galaxy types would fake a signal** larger than the registered 1.10.
- **A15 leaves an offset of about 1.7%** in this test. The draft, from a single run, gave 1.1%.
- **The same classifier must be used on both sides.** Small differences in how well it works move Q_s by several percent.
- **Q_s relies on IllustrisTNG having the right variety of shapes.** This was already true before A15. If TNG spirals vary too much, part of a "signal" would come from TNG, not from the survey.

## Weak points

1. **There is no check yet that TNG spirals have a realistic spread of shapes.** The table above shows why this matters. Huertas-Company et al. found that shape type and light profile are only weakly linked in TNG. One option is to compare TNG with real galaxies outside the survey's redshift range. That needs its own amendment.
2. **The cutoffs come from Galaxy Zoo 2,** which used other images and corrected its votes for distance. Galaxy Zoo DESI advises against splitting galaxies into classes at all, and prefers using the vote fractions directly.
3. **The spiral count may be too low for H.** The preregistration needs 620,000 classified spirals (F4). How many pass these cutoffs has not been counted. A15 does not set the cutoff for H.
4. **The 0.05 limit in the model check was proposed for this amendment.** It does not come from a paper.
5. **Whether the released model is the exact one behind the catalogue** still has to be confirmed.
6. **Spirals are less often satellites** than other types (Mandelbaum et al. 2006). A15 does not force this. A13 suggests an effect of about 0.02 or less.
7. **Spirals may sit in different halos than other galaxies of the same mass.** Studies disagree (Correa & Schaye 2020; Mandelbaum et al. 2006). A11 and A12 use one relation for all.
8. **It needs new image work.** The code places galaxies in r images only. This rule also needs g and z.

## Sources

- Willett et al. 2013, arXiv:1308.3496, Table 3: the cutoffs.
- Walmsley et al. 2023, arXiv:2309.11425: Galaxy Zoo DESI, its images and its released model.
- Huertas-Company et al. 2019, MNRAS: spiral shares in IllustrisTNG.
- Mandelbaum et al. 2006, MNRAS; Correa & Schaye 2020, MNRAS: halos and satellites by galaxy type.

## Notes from building it

- **The mock share is pooled** over the reference mocks (1 to 5,000, or ph000 to ph009 in the fallback), so that real differences between mocks stay.
- **Bins without any survey galaxy** are left alone, and the number of mock galaxies in them is reported.
- **The survey's share is counted among all its galaxies** with r < 19.0 and a redshift in range, not only the spirals.
- **Not built yet:** running the Galaxy Zoo DESI model, and placing galaxies in g and z images.
