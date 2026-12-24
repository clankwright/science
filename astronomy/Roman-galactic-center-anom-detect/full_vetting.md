# Vetting the 327 new strong gray stars (2026-12-24)

Input: `data/full/new_strong_gray.csv`. Result: `data/full/vetted.csv` (one row per star, column `group`). Scripts 98-102. Desktop only, no Nexus time.

| Group | Brighter | Fainter | All |
|---|---|---|---|
| Known variable (VSX or VIVACE within 1") | 16 | 25 | 41 |
| Varied in VVV 2010-2019 | 14 | 28 | 42 |
| Below the VVV level on Oct 7 or Oct 19 | 20 | 36 | 56 |
| Fade, no usable VVV history | 0 | 75 | 75 |
| Fade, other | 0 | 10 | 10 |
| Artifact risk (beside a saturated star, by eye: 132, 309) | 2 | 0 | 2 |
| **Open brightening: nothing found against it** | 101 | 0 | 101 |

## Open brightenings

- None is a confirmed microlensing event. Two dates cannot separate lensing from an eclipse ending, a pulsator or a flare.
- 92 of 101 have no VVV match: most are too faint for VVV. Only 9 have a VVV history (22, 76, 78, 80, 99, 129, 131, 185, 211); all 9 brightened toward or slightly above the VVV level, at most 0.35 mag above, so they are weak lens candidates.
- 24 brightened by more than 1 mag in both filters. Strongest: 1 (-2.36), 3 (-2.36), 12 (-1.91), 0 (-1.60), 25 (-1.55), 16 (-1.41 in F184).

## Checks

- **VVV:** VIRAC2 match within 0.2" (matches at 0.2-0.4" were neighbors 1-2 mag too bright). Varied = 30-day-median scatter >= 0.09 or excursion >= 0.25 mag, and scatter above 90% of field stars of the same Ks.
- **VVV level:** F213 = Ks + 1.98 (script 69) + 0.20 (search magnitudes minus Roman catalog, measured on 1,028 pool stars), after adding neighbor light within 0.5". "Below" = more than 0.35 mag fainter. Approximate for crowded stars.
- **VSX, VIVACE:** 3" cone per star, control star found in both. 7 and 37 matches, nearly all within 0.3"; expected chance matches within 1" about 1 and 3.
- **Gaia DR3 variables:** none (22 stars have any Gaia source). Control found.
- **OGLE/KMTNet 2026 alerts:** nearest is 63" away.
- **Skydex repo (9d68ce8c):** star 68 only, in `vvv-roman-faded-giants-galactic-centre`.
- **Not checked:** SIMBAD (both servers down on Dec 24), ATel, arXiv.

## Next

1. Forced photometry of the 24 brightest changes on Sep 15, Sep 30 and Oct 12 (script 61 method, public images, desktop). A steady level before Oct 7 supports lensing; earlier changes rule it out.
2. SIMBAD when it is back up.
