# Amendment A16: dependence of Q_s on the galaxy simulation

Approved by the author ("Approve A16"), 25 Dec 2026 (UTC). To be copied into the live preregistration. The code is `cold_fold_signatures/simulations.py`. No real mock, simulated or survey galaxy has been used.

## Amendment text

**A16. Dependence of Q_s on the galaxy simulation (approved 25 Dec 2026).** Mock shapes come from a galaxy formation simulation, so Q_s also tests that simulation.

- *Simulations:* the Q_s mocks are built three times, with galaxies from TNG100-1 (main), TNG50-1 and EAGLE Ref-L100N1504. A11 to A15 apply to each. Only the source of the galaxy images and magnitudes changes.
- *Agreement check, before unblinding:* Q_s is computed between the simulations, with the calibration mocks of one in place of the survey and the reference mocks of another as the mocks. This is done for all six ordered pairs. If the mean Q_s of any pair is below 1/1.10 or above 1.10, the simulations disagree by more than the smallest effect. H3 is then Not evaluable, and Q_s is reported as exploratory.
- *Positive claim:* Q_s must pass every registered threshold with all three simulations, each with the main and the low scatter model of A12.
- *Missing data:* if usable images cannot be obtained for all three, H3 is Not evaluable, and Q_s is reported as exploratory.
- *No tuning on real galaxies:* real galaxies are not used to test, choose or correct the simulations' shapes, inside or outside the survey's redshift range.
- *Wording of a positive result:* "Survey spirals vary less in these four features than spirals in the three simulations tested." It is not described as evidence for Cold Fold, or against the standard cosmological model.
- *Prior knowledge, disclosed:* published work already shows that the shapes of galaxies in TNG, EAGLE and SIMBA differ from those of real galaxies (Yesuf et al. 2026; Huertas-Company et al. 2019; Rodriguez-Gomez et al. 2019).

No survey statistic had been computed when this was chosen.

## Why not check TNG against real galaxies

That was the first idea: compare TNG spirals with real spirals just outside the survey, at redshift 0.10 to 0.12. It does not work, because **that comparison is Q_s itself.** On made-up galaxies, by `scripts/check_sample.py`, each cell is Q_s with the mock spirals named in the first column:

Means of 16 repeats. The largest standard error is 0.002.

| Spread in the mocks | Survey, no signal | Survey, signal of 1.10 | Check sample, no signal | Check sample, same signal | Signal left after correcting |
|---|---|---|---|---|---|
| Correct spread | 1.001 | 1.095 | 1.000 | 1.094 | 1.001 |
| 10% too much in c | 1.045 | 1.141 | 1.046 | 1.142 | 0.999 |
| 7% too much in e, R_e and c | 1.110 | 1.211 | 1.112 | 1.213 | 0.998 |
| 10% too little in e, R_e and c | 0.846 | 0.931 | 0.846 | 0.930 | 1.001 |

- **The check cannot tell the two cases apart.** A true signal and a TNG error both show up in the check sample in the same way.
- **Correcting TNG with the check sample would erase a true signal.** The last column shows Q_s back at 1.00 in every case, with the signal present in both samples.
- It would also reveal the likely survey result before unblinding.

The table also shows how little it takes: 7% too much spread in the shapes fakes a signal of 1.11. If the mocks have 10% too little spread, a true 1.10 reads 0.93.

## What the published work says

Yesuf et al. (2026, arXiv:2608.29893) compared real galaxies above 10^10 M_sun with TNG50, TNG100, EAGLE and SIMBA images made to look like the same telescope's. They report large mismatches (more than 5 sigma) in size, concentration, ellipticity and light profile, for every simulation. All of them have too few very flat galaxies. TNG was the closest. For concentration, TNG100 generally agreed better.

**This matters for H3 as a whole.** The simulations are already known to get galaxy shapes wrong. So Q_s may differ from 1 for reasons that have nothing to do with Cold Fold.

## Weak points

1. **H3 may well end as Not evaluable.** The published mismatches differ from one simulation to another, so the agreement check could fail. It has not been run, because it needs the simulated galaxies.
2. **All three simulations could be wrong in the same way.** Too few flat galaxies is such a case. Passing with all three does not rule this out, which is why the wording of a positive result is limited.
3. **TNG50 and TNG100 share the same physics.** They test resolution more than physics. EAGLE is the only independent model here.
4. **EAGLE images are not secured.** Its public database has colour pictures, which are not suitable for measuring light. Eisert et al. (2026) state that they release EAGLE images, but these are "survey-realistic": the blur and noise of the HSC survey are already in them. The mocks need noise-free images, because `injection.py` adds the blur and noise of the Legacy Surveys. No download link for the released images, and no noise-free version, was found. The authors may have to be asked.
5. **TNG50 is small,** so it has few massive spirals, and the same ones will be used many times.
6. **TNG50 is not in the magnitude catalogue named in A14.** Its magnitudes would have to be measured from its images. The same goes for EAGLE unless its own dust-corrected magnitudes are used.
7. **It costs more:** three sets of images to place and measure, and six Q_s runs for a positive claim.
8. **SIMBA is left out** because its particles are about 10 times heavier. A 10^10 M_sun galaxy has only about 550 star particles.

## The alternative that was not chosen

Making Q_s exploratory now, with only H and B as confirmatory. That is simpler, and it avoids most of the image work. It is still possible at any time before unblinding, with its own amendment.

## Sources

- Yesuf et al. 2026, arXiv:2608.29893: real galaxies compared with TNG, EAGLE and SIMBA.
- Eisert et al. 2026, MNRAS, 549, stag1057, arXiv:2601.19148: release of survey-realistic EAGLE and SIMBA images (section 2.3.3 and Data Availability).
- Huertas-Company et al. 2019, MNRAS; Rodriguez-Gomez et al. 2019, MNRAS, arXiv:1809.08239: shapes in IllustrisTNG.
- Trayford et al. 2017, MNRAS, arXiv:1705.02331; Camps et al. 2018, arXiv:1712.05583: EAGLE images and magnitudes.
- IllustrisTNG data specifications, "Synthetic Stellar Light Images with HSC-SSP Realism": noise-free image files.

## Notes from building it

- **Added after approval, 25 Dec 2026:** the January 2026 image release in weak point 4 and its source. The amendment text did not change.
- **What the code does:** `compare_simulations` runs the agreement check, and `positive_q_s_claim` applies the claim rule. Both raise an error if any simulation or result is missing.
- **The agreement check** uses the main scatter model of A12 for all three simulations. The text does not name the model.
- **The limits 1/1.10 and 1.10** themselves count as agreement.
