# What a rerun reproduced (2026-12-22)

Levels are those of README, "Reproducing the microlensing note". Levels 1 and 2 ran in a new environment built from `requirements.txt`, in a clean copy of the project without `out/`.

## Level 1: fits, figure, note

| Item | Result |
|---|---|
| 11 point-lens fits | reproduced |
| Photometry CSV | identical when rebuilt from the stored tables |
| Figure 1 | same content; 0.6% of pixels differ, probably the randomly drawn gray curves |
| `rnaas/note.tex` | compiles with tectonic |

The script gives chi2 5.7505 and 5.1523 for Candidates 1 and 3, which round to 5.8 and 5.2. The note said 5.7 and 5.1 and was corrected.

## Level 2: candidate list from the stored selection tables

| Item | Result |
|---|---|
| Targets for image photometry | 6,222 plus 26 controls, as documented |
| Short list | 92 stars, 86 new, as documented |
| Short-list fits | 73 match `relaxed_vetting.md` |
| First search | 421 and 14 stars, the same stars |

Undocumented cut found: 11,930 stars became 6,222 by keeping those without a VIRAC2 match, or with (variability percentile < 70 or fewer than 50 detections) and |m213 - (Ks + 1.85)| < 0.5. `m213` is the Oct 19 magnitude. Accepting a match on either Oct 7 or Oct 19 keeps 6,868. Of the 646 extra stars, 4 brightening ones had not been tested (catalog values; three later passed, see `archive_check.md`):

| RA | Dec | dm | Remark |
|---|---|---|---|
| 265.38028 | -29.40392 | -0.74 | best of the four |
| 265.67063 | -29.48275 | -0.59 | |
| 266.81142 | -29.04987 | -0.72 | flagged pixels |
| 267.94378 | -28.76132 | -1.03 | probably saturated |

The nine candidates are unaffected.

## Level 3: raw data

Checked for one star only, tid 3006 (Candidate 7), with `analysis/79_check_subset.py`.

| Item | Result |
|---|---|
| Exposure lists from MAST | 4,536 + 4,536 + 1,512 = 10,584, as documented |
| Catalog changes, one Oct 19 F213 catalog | 174 pool stars compared: 96% identical, 7 differ by 0.001 to 0.092 mag |
| Catalog changes, one Oct 19 F184 catalog | the 1 pool star compared is identical |
| Image photometry | 18 exposures agree with `rnaas/roman_photometry.csv` within 0.011 mag, all well below the errors (0.005 to 0.37 mag) |

- **The 7 differing stars:** all lie under Oct 7 exposure `r0105403009001001020_0003_wfi05_f213`. The rerun used it with this Oct 19 catalog; the stored tables did not, although they used it with neighboring ones. Cause unknown: the original logs and caches were not available. Two of the 7 would now fail the cut on steadiness within the night (`zs < 3`), so a full rerun can give a slightly different candidate list. How often this happened elsewhere was not measured.
- **Downloads:** images are about 200 MB each and often timed out. Scripts 19, 54 and 61 skip a file after repeated failures and only print `retry` lines. Run them again until no exposure is missing (finished files are kept). For this check the last 5 of 21 images were fetched with curl and measured with the same functions.

## Not rerun

- The full catalog comparison and the photometry of all 11,099 images.
- Scripts 59, 63 and 64 (VVV queries), 69 to 72, 22 and 23, and the `select` and `plan4_check` steps of 20 on real input.
- Scripts of other parts of the project (asteroids, Kuiper belt, dust maps, viewer).
