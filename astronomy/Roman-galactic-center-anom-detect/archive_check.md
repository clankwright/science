# Other data on the nine candidates (checked 2026-12-22)

Question: is there public photometry from September to November 2026, or a pre-event brightness, that tests the lens interpretation?
Candidate numbers are those of `rnaas/note.tex`. Scripts: `analysis/74_euclid_baseline.py`, `78_euclid_fit.py`.

## What exists

| Source | Result |
|---|---|
| Roman (MAST, all programs, 1" search) | Nothing after October 20. Only the dates already used. Program 1063 points at Candidate 8 on October 12, but all its exposures are darks |
| OGLE EWS 2026 (952 events), KMTNet 2026 (2,248) | No event at any candidate. Nearest: 62" (4), 147" (6), 244" (3), 270" (2), 529" (9), over 900" for the rest |
| KMTNet light curves | 2026 data are proprietary until 2027-07-01 |
| OGLE light curves | The public photometry database holds OGLE-II only; nothing from 2026 |
| MOA alerts 2026 | **Not checked:** the alert pages return 404 or time out |
| ZTF alerts (ALeRCE), 5" | None at any candidate |
| Rubin alerts (Fink), 3" and 0.5 degree | None, even within 0.5 degree, so these fields have no Rubin coverage yet. The same search works on a control field, and the stream was running in October |
| Gaia alerts | None within 70", but the list ends 2025 January, when Gaia stopped observing |
| Euclid Galactic Bulge Survey (Q2, 2025 March 23-24) | Covers Candidates 2 and 3. Candidate 4 falls 25" off the detectors in the nearest image. The rest are outside the survey |
| ATel | Not checked (this address is blocked) |

## Euclid baseline for Candidates 2 and 3

VIS (0.55-0.90 um), 0.2" apertures, 16 and 12 usable-field images over 2.5 h. The expected VIS magnitude at the October 7 brightness comes from
comparison stars of similar brightness and color.

| | Change from Oct 7, 2025 March | Flux relative to Oct 7 | Comparison stars with as large a residual |
|---|---|---|---|
| Candidate 2 | +0.39 +- 0.03 mag | 0.70 | 0 of 660 |
| Candidate 3 | +0.27 +- 0.02 mag | 0.78 | 0 of 324 |

- A second color relation, which does not use the October 12 data, gives +0.40 and +0.27.
- Candidate 2: VVV agrees. Ks 16.56 is F213 18.54 with the 1.98 offset, against 18.07 on October 7: flux 0.65 in 2010-2019.
- Both were already brightening on October 7. Total rise above the baseline: 2.4 times (2) and 1.6 times (3), not 1.71 and 1.26.
- Point-lens fits with the Euclid point (same grid as the note):

| | Points | chi2 | Peak (MJD) | tE (days) | Baseline flux |
|---|---|---|---|---|---|
| 2, Roman only | 12 | 6.0 | 61330.0-61330.5 | 12-195 | 0.53-0.69 |
| 2, with Euclid | 13 | 8.2 | 61330.0-61330.5 | **12-17** | 0.65-0.70 |
| 3, Roman only | 9 | 5.2 | 61330.0-61359.0 | 3-400 | 0.05-0.98 |
| 3, with Euclid | 10 | 5.3 | 61330.5-61337.5 | 12-104 | 0.74-0.82 |

Limits: VIS is not a Roman filter; two dates 19 months apart cannot exclude slow variability in between; the tE range depends on the
0.04 mag error given to the Euclid point.

## Per candidate

| Candidate | New evidence | Effect | Note wording |
|---|---|---|---|
| 1 | None | None | No change |
| 2 | Euclid | Supports a lens; timescale now 12 to 17 days | Add the Euclid baseline and the timescale |
| 3 | Euclid | Supports a lens; the rise is real and starts from a lower level | Add the Euclid baseline and the narrower peak date |
| 4, 5, 6 | None | None | No change |
| 7, 8, 9 | None | Neither for nor against. Still three dates, outbursts not excluded | No change; the present caution is needed |

Only survey teams have more on 7 to 9: KMTNet (proprietary), OGLE and PRIME (near-infrared, South Africa, better suited to these red stars).

## The VVV cut of the second search, and the stars it dropped

The 11,930 stars of the second search were cut to 6,222 before the image photometry. The rule was never written down; it was recovered
from the stored tables and reproduces all 6,222 (`analysis/76_pool_tables.py targets`). A star with a VVV match was kept only if
Ks + 1.85 was within 0.5 mag of its **October 19** F213. That is the October 7 / October 19 mix-up again: a star at its VVV level on October 7 that
then brightened by more than 0.5 mag was dropped.

- The rule with either date gives 6,868 stars: 646 more, nearly all fades that end below the VVV level (not lens-like).
- 11 of the added stars brighten. Seven are Candidates 1 and 2 or stars of Cao et al. Four had never been tested (catalog values):

| RA, Dec | F213 Oct 7, Oct 19 | Change F213 / F184 | Remark |
|---|---|---|---|
| 265.38028, -29.40392 | 18.74, 18.00 | -0.74 / -0.76 | Unflagged, two Oct 7 exposures: the best of the four |
| 265.67063, -29.48275 | 17.51, 16.92 | -0.59 / -0.60 | Unflagged, one Oct 7 exposure |
| 266.81142, -29.04987 | 16.93, 16.21 | -0.72 / -0.72 | Flagged, one Oct 7 exposure |
| 267.94378, -28.76132 | 13.90, 12.86 | -1.03 / -1.03 | Flagged, probably saturated |

Tested on 2026-12-22 with the image photometry, fits and report checks used for the others (`analysis/80_dropped_four.py`, photometry in
`data/dropped_stars_photometry.csv`). Three pass; one cannot be measured.

| RA, Dec | Change Oct 12 (F158) | Change Oct 19-20, F213 / F184 | VVV 2010-2019 | Lens fit with VVV level | Result |
|---|---|---|---|---|---|
| 265.38028, -29.40392 | -0.18 | -0.79 / -0.81 | Ks 16.81 = F213 18.79, 0.05 mag from Oct 7; 23rd percentile, 30-day scatter 0.08 | chi2 1.0, 6 points | Passes |
| 265.67063, -29.48275 | -0.13 | -0.61 / -0.61 | Ks 15.72 = F213 17.69, 0.18 mag fainter than Oct 7; 52nd percentile, scatter 0.06 | chi2 0.2, 6 points | Passes |
| 266.81142, -29.04987 | -0.12 | -0.71 / -0.70 | Ks 15.00 = F213 16.97, 0.04 mag from Oct 7; 19th percentile, scatter 0.03 | chi2 0.2, 6 points | Passes, the strongest |
| 267.94378, -28.76132 | - | - | Ks 11.93, scatter 0.20 | - | Saturated on every date checked; not usable |

- Third star: five F213 exposures on Sep 29-30 are 0.72 to 0.74 mag fainter than Oct 19, so it was flat until Oct 7. Its Oct 7 exposure has 5 flagged pixels in the aperture; the September images, free of that problem, give the same change.
- Difference images show one clean, centered source for each of the three.
- No OGLE or KMTNet 2026 event within 29', nothing in VSX, Gaia DR3 variability or the Skydex repository. SIMBAD did not answer (gateway errors): **not checked**. ATel not checked.
- All three were at their 2010-2019 level on October 7 and then rose in both filters equally. Peak date and timescale are open (tE 3 to 160 days), and F062 is too faint to exclude outbursts.
- They are at least as well supported as Candidates 7 to 9, which have no measured quiet level. They are Candidates 10 (266.81142), 11 (265.38028) and 12 (265.67063) of the note. They pass every numerical cut of `65_vet_select.py`.
