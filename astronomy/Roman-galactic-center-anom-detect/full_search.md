# Search 2, F213 and F184: every pixel, Oct 7 against Oct 19 (run 2026-12-23)

All 504 Oct 19 detector positions, both filters, against about 10 overlapping Oct 7 images each. No detector failed. Median usable area 92% (lowest 30%).
Scripts: `analysis/90` (engine), `95` (run), `96` (score), `97` (lists). Lists: `data/full/changes.csv` (all), `data/full/new_strong_gray.csv` (strong, new). Image stamps are only in `out/.cache/full95` and on the Nexus (`roman_gc/full95`).

## Result

**6,261 stars changed** at S/N > 8 in both filters, same sign, star-like: 4,105 brighter, 2,156 fainter. 5,223 of them are not in the earlier relaxed pool.

| Subset | Stars | Not in the earlier pool |
|---|---|---|
| S/N > 12 | 1,930 | 1,520 |
| S/N > 12, more than 0.5 mag in both filters, same change in both | 437 | 327 (153 brighter, 174 fainter) |
| same, more than 1 mag | 68 | 56 (25 brighter) |
| S/N > 12 but too faint on one date for a magnitude | 176 | not counted |

The 48 strongest of the 327 were checked by eye: all are clean single points at a star. None of the new stars is vetted (VVV history, other dates, prior reports). Most are probably ordinary variables. None should be called a microlensing candidate yet.

## How far to trust it

46 detectors also got fakes and a same-night control.

| S/N above | Real | Control | Fakes at F213 17.5-18.5: 0.3 mag | 0.5 mag | 1 mag |
|---|---|---|---|---|---|
| 6 | 2,445 | 902 | 0.80 | 0.86 | 0.86 |
| 8 | 853 | 79 (9%) | 0.61 | 0.86 | 0.86 |
| 10 | 445 | 12 (3%) | 0.42 | 0.81 | 0.86 |
| 12 | about 270 | 0 | | | |

- **The control is not perfect:** it covers less area (81% against 93%), mostly has one reference image per pixel, and cannot show an artifact that differs between Oct 7 and Oct 19.
- **More brighter than fainter (1.9 to 1) is not explained.** Among the 327 strong ones the numbers are about even.
- **Short-period variables are in the list.** F184 was taken 2.5 h before F213 on Oct 7 and 2 h after it on Oct 19. 1,658 stars (before the clump cut) changed in opposite directions in the two filters; on the control detectors that is 116 against 1. A similar number probably changed in the same direction by chance and sits in the 6,261.

## Known stars

Of the twelve candidates, 8 come back (2, 3, 5, 7, 8, 9, 11, 12). 60 of the 92 short-list stars pass; 13 more are seen at S/N 6 to 8.

| Lost | Why |
|---|---|
| Candidate 1 | saturated on Oct 19 in both filters |
| Candidate 6 | its only reference image is saturated there in F184 |
| Candidate 10 | its only reference image has flagged pixels there |
| Candidate 4 | detector edge, removed by the mask for badly subtracted blocks |

The fakes include the mask loss but not saturation, so completeness for bright stars (about F213 < 16) is worse than the table says.

## Cuts changed after the pilot

- The shape limit grows with S/N (chi2 < 1.5 + (0.015 S/N)^2). The fixed limit had rejected Candidate 5 at S/N 200. Below S/N 30 it changes little.
- S/N > 20 is exempt from the clump cut. This was decided after the run: the control has no clumped false detection that strong. It adds 20 stars, Candidate 9 among them.

## Cost

About 3 credits, calculated from server hours (first tests from 08:37 UTC, last detector 13:49 UTC, 12 minutes in the evening to copy results). The exact stop time is not known: the Nexus logged us out at about 12:52 UTC, during its maintenance. The run itself was not interrupted.

## Next

1. Vet the 327 on the desktop: VVV history and prior reports. Forced photometry on the other dates (Sep 15, Sep 30, Oct 12) needs a short Nexus run.
2. Recover Candidate 4-type losses with a finer mask at detector edges, if completeness matters for a paper.
