# Vetting the 11 strongest new relaxed-pool stars (2026-12-22)

Stars with |dm| >= 0.5 from `out/relaxed/vet_shortlist_pool.csv`, minus tids 5867 and 3825 (the note's Candidates 4 and 5) and tid 6173 (the former Candidate 6). Scripts `analysis/69` to `73`. Figure: `relaxed_vetting.png`.

## Correction: tid 6173 does not fade below its VVV level

- `m213` in the relaxed-pool tables is the **Oct 19** magnitude (`m5` in 54, copied by 58). It was read as Oct 7 on 2026-12-20.
- Catalog F213 for tid 6173: 15.99 on Oct 7, 16.97 on Oct 20. VIRAC2: Ks 15.20 = 17.19 AB with the local offset (1.99), 2nd to 98th percentile 17.06 to 17.44. So Oct 20 is at the old level, 0.2 mag above its mean, and Oct 7 was 1.2 mag brighter.
- A lens tied to the VVV baseline fits: chi2 1.5 for 7 Roman points plus the VVV level. The reason given for dropping Candidate 6 is wrong.
- The Zenodo v3 note quotes F213 17.2 and 16.5 for Candidates 4 and 5 with no date (fixed in the 2026-12-22 draft). These are Oct 19 values. Oct 7 is 18.75 and 19.00.

## Result

Tids 3006, 5498 and 628 are Candidates 7, 8 and 9 in the 2026-12-22 note draft.

Flux is relative to Oct 7. VVV is the 2010-2019 level on the same scale, 1 sigma. chi2: free baseline / baseline tied to VVV (5 Roman points; one more with VVV). Constant-flux chi2 is 400 to 7,700 for all.

| tid | RA, Dec | F213 Oct 7 | Oct 12 | Oct 19-20 | VVV | chi2 | Verdict |
|---|---|---|---|---|---|---|---|
| 3006 | 266.27648, -29.82689 | 17.68 | 1.43 | 0.46 | 0.00 +- 0.17 | 2.4 / 2.5 | Good candidate |
| 5498 | 266.81044, -27.59163 | 17.30 | 0.69 | 0.45 | 0.08 +- 0.10 | 1.2 / 1.6 | Good candidate, decline only |
| 628 | 265.40538, -28.82965 | 16.93 | 0.67 | 0.38 | -0.26 +- 0.31 | 0.2 / 1.6 | Good candidate, decline only |
| 5065 | 266.12700, -28.97068 | 19.13 | 1.14 | 1.61 | 0.06 +- 0.36 | 0.4 / 0.5 | Possible, still rising |
| 2354 | 267.27747, -28.00640 | 19.85 | 1.13 | 2.05 | 0.72 +- 0.56 | 0.1 / 0.1 | Possible, still rising |
| 2075 | 266.80242, -28.83600 | 19.48 | 1.55 | 1.67 | 1.41 +- 0.57 | 0.3 / 1.4 | Possible, weak |
| 4579 | 267.32049, -28.85637 | 20.66 | 1.60 | 1.63 | 1.05 +- 0.83 | 2.9 / 3.0 | Possible, weak |
| 2965 | 266.50151, -29.39057 | 20.05 | 0.98 | 1.67 | 1.05 +- 0.54 | 5.2 / 5.2 | Possible, weak |
| 5504 | 266.89207, -27.65207 | 19.49 | 1.02 | 0.65 | 0.92 +- 0.28 | 0.8 / 2.3 | Doubtful |
| 2799 | 267.48439, -28.03337 | 19.82 | 2.35 | 2.15 | 1.49 +- 0.39 | 4.0 / 14.9 | Doubtful |
| 2022 | 267.40546, -27.73397 | 18.69 | 1.66 | 1.66 | 1.75 +- 0.15 | 0.6 / 36.6 | **Not microlensing** |

## Reasons

- **3006:** rises then falls, peak Oct 10-11 (MJD 61323.8-61324.4). Absent in VVV, so the baseline is far below every Roman point. The only one of the 11 seen on both sides of a peak.
- **5498, 628:** fade steadily and are still well above VVV on Oct 19, so there is no fade below baseline. The peak was on or before Oct 8 and was not seen; a fading outburst fits as well. 628 is v5324 in NOTES.md.
- **5065:** Oct 7 is already above the forced VVV level (2.6 sigma). VIRAC2 has a rejected source 0.2" away at about the Oct 7 brightness (11 detections), which disagrees, so the baseline is uncertain.
- **2354:** VVV agrees with Oct 7 as the baseline, within a large error.
- **2075, 4579, 2965:** too faint for VVV to test a fade below baseline. 2965 is flat on Oct 7 and 12, so it needs a short event (tE under about 50 d).
- **5504:** flat on Oct 7 and 12 at about the VVV level, then drops 0.5 mag. That looks more like a dimming (for example an eclipse) than a lens, but VVV allows a lens at about 1 sigma.
- **2799:** the jump by Oct 12 is too steep for a point lens unless the star was much fainter before, and VVV sees it brighter than on Oct 7 (1.2 sigma). With the Oct 12 error doubled to 0.15 mag, chi2 is 8.9; at 0.3 mag it is 5.0. Not excluded.
- **2022:** Oct 7 is 0.6 mag below its VVV level and fainter than all 121 good VIRAC2 epochs (faintest 18.38). Oct 12 and 19 are at the VVV level. It dimmed and recovered. chi2 stays above 25 even with a 0.3 mag Oct 12 error. Equal F184 and F213 depth rules out dust; an eclipse is possible.

All 11 are real, on-target changes in the difference images. F184 and F213 change equally within about 2 sigma for all of them; dust would give a 0.18 to 0.36 mag difference.

## Limits

- Three dates and five lens parameters: a good chi2 is a weak test. Timescales are unconstrained (mostly 1 to 300 d).
- No star has a usable F062 change, so color is tested over F184-F213 only. Outbursts are not excluded for any star, including the good candidates.
- Oct 12 comes from F158 after removing a color term calibrated on 1,984 pool stars: dm158 - 0.355 (dm129 - dm158), scatter 0.037 mag. The correction is an extrapolation for 2075 and 4579.
- Forced VVV photometry (71): PSF fit at Roman positions, 4 to 24 images per star. Errors include the scatter of 8 to 14 comparison stars. Checks: tid 6173 gives 17.12 (VIRAC2 17.19), tid 2022 gives 18.13 (18.08).

## Prior reports (2026-12-22)

| Check | Result |
|---|---|
| OGLE EWS (952) and KMTNet (2,248) 2026 alerts | Nearest is 529" (tid 628, OGLE-2026-BLG-0799) |
| VSX, Gaia DR3 variability, 2" | None |
| Skydex repo at 85e26798, 26,464 files | None within 3" (scanner finds the two known controls) |
| arXiv since Oct 7 | No bulge transient or microlensing paper on these data. 2612.34368 has Roman candidates in the LMC, not here |
| SIMBAD | **Not rechecked:** mirror timed out. Clean on 2026-12-20 |
| ATel | **Not checked for these 11:** the site blocked this machine after a too-fast page scan. A web search found nothing |
