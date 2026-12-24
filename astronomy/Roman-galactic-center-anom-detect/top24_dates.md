# The 24 strongest open brightenings on the other dates (2026-12-24)

Table: `data/full/top24_dates.csv`. Scripts 103 (cutouts), 104 (all-star PSF fit), 105 (comparison). Public images, desktop only.

| Result | Stars |
|---|---|
| **Strong (7):** still near the Oct 7 level on Oct 12, then 1.3 mag or more brighter on Oct 19 in both filters | 1, 3, 12, 0, 25, 237, 4 |
| Possible (4): same pattern, but faint, crowded or a smaller rise | 9, 97, 162, 178 |
| Unclear (11): Oct 12 error too large to tell | 8, 16, 48, 64, 109, 125, 209, 244, 245, 246, 305 |
| No Oct 12 image (1) | 240 |
| **Ruled out (1):** 0.9 mag brighter on Sep 30 than on Oct 7, so it varies repeatedly | 202 |

- The strong pattern fits lensing on the rise and argues against a short eclipse on Oct 7. It does not rule out a flare, an outburst or an irregular variable.
- Only star 202 has September images, and it failed that test. The other 23 have no Roman data before Oct 7.
- None of the 24 was fainter on Oct 12 than on Oct 7 by more than 2 sigma. None changed within hours on Oct 7 beyond what similar neighbors show.
- 14 of the 24 exceed 1 mag in both filters in this fit; the search used a fainter Oct 7 level for blended stars.

Best first: 1 (-2.2 / -2.1 mag, Oct 12 -0.23 +- 0.09), 3 (-1.7 / -1.7, -0.03 +- 0.14), 12 (-1.3 / -1.4, -0.20 +- 0.12).

## Method and checks

- Oct 12 has no F213 or F184. The brightness expected at the Oct 7 level is predicted for F129 and F158 from the 80 stars nearest in color and magnitude; the error is their scatter.
- Cutouts are identical to the full file (data and flags, one image tested).
- Candidate 5: Oct 12 -0.44 (stored -0.36), Oct 19 -2.40 / -2.52 (stored -2.49 / -2.47).
- Two of 307 cutouts did not download (star 9 F129 Oct 12; star 202 F213 Sep 30, four others used). Two more had too few PSF stars (star 64 F158, star 202 Sep 15).
- Verdict cuts were set after seeing the table: rise + 2 sigma < 0.6; strong also needs > 0.9 mag in both filters, Oct 12 error < 0.3 and Oct 7 spread < 0.35.

## Next

Later images decide: a lens rises and falls once, smoothly, and equally in all filters.

Archive search on 2026-12-24 (script 106, all Roman programs, public MAST): **no image of any of the 24 stars after Oct 20 or before Sep 14.** Two independent searches agree (30' cone around each star; every pointing on the sky by date). The control query found the known Oct 19 images. The newest public Roman image anywhere is from Dec 23. Planning documents put the next bulge visibility window at about February to April 2027.
