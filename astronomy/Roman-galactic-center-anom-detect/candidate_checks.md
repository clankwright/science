# Three checks on the twelve candidates (2026-12-22, analysis/81-88)

Not in the note or on Zenodo. Tables: `data/checks/`.

## 1. The star next to Candidate 10

Skydex `roman-program-1054-bulge-eclipsing-binary-template-search` lists a template match at 266.81112 -29.04944 (trial period 0.19 d, depth 0.12 mag, FAP 0.005). It is one of 537 template passes, not one of their two pixel-checked finalists. Measured with `analysis/84_c10_neighbor.py`:

- **Distance:** 1.815", 16.5 pixels. Candidate 10's aperture has a radius of 2 pixels and its sky ring runs from 6 to 10, so the neighbor's core is in neither.
- **Neighbor's light in the aperture**, from the PSF wings of 150 stars per filter: 0.1% of Candidate 10's Oct 7 flux (3 sigma upper limit 0.6%). Its 0.12 mag dips would change Candidate 10 by under 0.001 mag, its complete disappearance by under 0.006 mag. The brightening is 0.70 mag.
- **The neighbor did not change:** Oct 7 minus Oct 19 is -0.013 ± 0.013 mag in F213 and -0.019 ± 0.011 in F184.
- **It could not supply the light:** Candidate 10 gained 0.9 times its Oct 7 flux; the neighbor's total flux is 1.1 times.
- **The added light is on Candidate 10** (check 3), and the flux at the neighbor's position in the difference images is -0.4% (F213) and -0.7% (F184) of Candidate 10's added light.
- **Side note:** on the five Sep 29-30 F213 images of this field the neighbor sits on the first pixel column of the detector (x = -0.2 to 0.8). If the F146 images were pointed the same way, its "eclipses" may be an edge effect. The F146 images were not checked.

**Result: the neighbor does not explain the brightening.**

## 2. False positives: control lists through the cuts

Same code and cuts as the real search, on control lists that contain no real, same-direction 12-day change:

- **split-night:** the first Oct 7 dither against the other two, in both filters.
- **opposite sign:** Oct 7 to Oct 19-20, but F184 must change by the same amount in the *opposite* direction.
- **scrambled:** each star's F184 change is taken from another star within 0.5 mag on the same detector (mean of 10 draws).

**A. Catalog stages (54, 58-60, 76), 11 of 28 random fields (198 of 504 detectors, 39%).** The real list remade here has 12,190 stars, 12,163 of them in the stored pool.

| Stage | Real | Split-night | Opposite sign | Scrambled |
|---|---|---|---|---|
| F213 and F184 both change, matched | 34,942 | 40,325 | 34,942 | 5,436 |
| Required sign | 28,399 | 32,518 | 6,543 | 2,834 |
| Same size, at least 0.2 mag | 12,190 | 13,568 | 1,513 | 399 |
| At least 0.3 mag | 4,607 | 5,181 | 543 | 166 |
| VVV-quiet or unmatched (vetting targets) | 2,449 | 2,477 | 295 | 117 |

**The catalog stages alone do not separate real changes from false ones:** one night against itself gives as many targets as 12 days.

**B. Image stages (61-65) on control stars.** Images (180 downloaded, 130 used) cover only some of the targets, so these are samples. Split-night uses the first dither in the role of Oct 19. The opposite-sign sample favors the detectors richest in such stars. Real stars are the full counts for the same 11 fields, from the stored photometry.

| Stage | Real | Split-night | Opposite sign | Scrambled (own F184) |
|---|---|---|---|---|
| Start | 2,436 | 112 | 29 | 28 |
| Measured in both filters | 1,923 | 79 | 21 | 7 |
| forced | 877 | 14 | 2 | 1 |
| catalog | 727 | 10 | 2 | 1 |
| f062 | 678 | not run | not run | not run |
| center | 88 | 1 | 2 | 0 |
| steady | 80 | 1 | 2 | 0 |
| oct12, sept | 78 | not applicable | not run | not run |
| noflag | 42 | 0 | 2 | 0 |
| vvv | 30 | 0 | 1 | 0 |
| of these, at least 0.5 mag | 3 | 0 | 0 | 0 |

The opposite-sign survivor (267.59064 -28.89377, F213 = 20.0, +0.33 and -0.29 mag) has no VVV match, so VVV could not remove it. The other one VVV removed (scatter 0.13 mag). F184 and F213 were taken hours apart, so short-period variables can do this.

**C. Image stages on stored photometry of the 6,222 real targets (`analysis/86_null_stored.py`).**

| Stage | Real | Split-night: 3,838 stars, one try each | Opposite sign | Scrambled (200 draws) |
|---|---|---|---|---|
| forced to vvv, all cuts available | 92 | 4 | 0 | 12 |
| at least 0.5 mag | 16 | see below | 0 | 0.8 |

Split-night with every possible choice of exposure (8,942 tries): 11 survivors, 1 of them at least 0.5 mag. No split-night survivor is on the published short list. This split-night version has no catalog, flagged-pixel or F062 cut, so it overstates the rate.

**What this means**

- Scaled to 6,222 targets, C gives about 6 or 7 single-night fakes in the 92-star short list, and about 0.7 in the 16 stars of 0.5 mag or more.
- Scrambled: if F213 and F184 changes were unrelated, 12 of 92 would still agree by chance, 0.8 of 16 above 0.5 mag. It starts from stars that really changed, so it tests the color match, not whether the change is real.
- The opposite-sign sample leaves 1 of 29. Scaled to 295 that is about 10 stars against 30 real ones in the same fields, with a very large error (one star). Part of the 0.3 to 0.5 mag short list may be short-period variables. None was found at 0.5 mag or more.
- Unlike Cao et al. (573 control survivors, 0 at top grade), we did not push every control star through the image stage: 169 of about 3,900 were measured. 0 of 112 split-night stars surviving still allows up to 3% (95%), so B on its own is a weak limit; C is the stronger one.
- The stages were run as counts only. The by-eye look at difference images (66, 68) and the prior-report check (67) reject nothing by rule and were not run on control stars.
- Candidates 1 to 3 entered by an earlier route and 10 to 12 were added after the VVV-level flaw was found (`archive_check.md`), so these rates apply directly only to Candidates 4 to 9. Candidate 3 (0.24 mag) is below this chain's 0.25 and 0.3 mag limits.
- The split-night lists miss some overlaps with fields that were not downloaded.

## 3. Where the changed light is

PSF-matched difference images (Oct 19-20 minus Oct 7), F213 and F184, `analysis/83_centroids.py`. All 24 show one clean source of a single sign on the star.

"vs catalog": centroid of the changed light minus the star's position in the Oct 19-20 Roman catalog. "vs star itself": minus the star's own centroid in the kernel-matched Oct 7 image; this is the quantity Cao et al. quote as 3 ± 4 mas. Units are mas (1 pixel = 110). Errors are per axis, from 50 to 147 constant stars per image treated the same way (their light, scaled to the candidate's change, added to the difference image at their place). "Farther" is the share of those stars with a larger offset; their offsets have long tails, so read this rather than offset / error.

| Cand. | Change F213 | vs catalog, F213 (E, N) | farther | vs star itself, F213 (E, N) | farther | vs catalog, F184 (E, N) | farther | vs star itself, F184 (E, N) | farther |
|---|---|---|---|---|---|---|---|---|---|
| 1 | -0.82 | -12 ± 15, +3 ± 15 | 64% | -23 ± 11, -5 ± 6 | 16% | +3 ± 20, -10 ± 20 | 86% | -4 ± 15, -17 ± 26 | 62% |
| 2 | -0.62 | +10 ± 14, +13 ± 20 | 53% | -4 ± 4, -12 ± 6 | 13% | +8 ± 13, +18 ± 21 | 52% | -2 ± 5, -19 ± 7 | 26% |
| 3 | -0.25 | +1 ± 22, -7 ± 17 | 92% | -27 ± 11, -4 ± 9 | 27% | +4 ± 17, -4 ± 20 | 92% | -6 ± 10, +5 ± 12 | 79% |
| 4 | -1.52 | -4 ± 16, +9 ± 17 | 81% | +12 ± 4, +6 ± 4 | 92% | +6 ± 16, +15 ± 15 | 58% | -11 ± 6, -11 ± 5 | 91% |
| 5 | -2.60 | -28 ± 10, -31 ± 11 | 9% | -5 ± 3, -1 ± 3 | 33% | -7 ± 11, -5 ± 9 | 61% | -10 ± 4, -2 ± 5 | 39% |
| 6 | +1.01 | -6 ± 11, -3 ± 13 | 82% | -1 ± 1, +1 ± 1 | 56% | -19 ± 14, -40 ± 14 | 13% | -4 ± 2, -13 ± 3 | 16% |
| 7 | +0.83 | -12 ± 13, +14 ± 15 | 52% | -3 ± 3, +2 ± 2 | 38% | +47 ± 16, +47 ± 17 | 8% | -9 ± 7, +6 ± 5 | 28% |
| 8 | +0.90 | -12 ± 15, +7 ± 15 | 62% | +0 ± 1, -1 ± 2 | 80% | -38 ± 19, +25 ± 16 | 13% | -2 ± 3, +2 ± 2 | 49% |
| 9 | +1.06 | +18 ± 13, +6 ± 18 | 46% | +2 ± 2, -1 ± 1 | 65% | +11 ± 14, +16 ± 18 | 43% | +0 ± 2, +2 ± 2 | 65% |
| 10 | -0.70 | +4 ± 9, +2 ± 14 | 92% | +3 ± 4, +13 ± 7 | 15% | +11 ± 8, +7 ± 11 | 54% | +3 ± 5, +2 ± 8 | 95% |
| 11 | -0.86 | +5 ± 19, +13 ± 16 | 70% | -4 ± 5, -1 ± 5 | 72% | +20 ± 19, +48 ± 19 | 12% | +1 ± 9, -0 ± 6 | 99% |
| 12 | -0.63 | +3 ± 10, +4 ± 11 | 90% | -5 ± 5, +1 ± 6 | 68% | -9 ± 12, +2 ± 15 | 80% | -15 ± 11, +0 ± 7 | 32% |

- **Against the star itself:** median 5 mas in F213, 10 in F184; largest 27 mas (Candidate 3, F213) and 19 mas (Candidate 2, F184). At least 13% of constant stars are farther off in every case.
- **Against the catalog:** median 13 mas in F213, 18 in F184. Largest: Candidate 5 in F213 (42 mas, 9% of constant stars farther) and Candidate 7 in F184 (67 mas, 8%). With 24 tests, two or so below 10% are expected, and neither repeats in the other filter or against the star's own centroid.
- **No candidate's light comes from a neighbor.** A blend closer than about 0.02 to 0.03" cannot be excluded.
- Candidate 10's Oct 7 catalog position is 57 mas from its Oct 19 one. Its Oct 7 images have 5 flagged pixels in the aperture, the likely cause; the difference centroid is 4 mas from the Oct 19 position.
- Limit: the constant stars are brighter than the faintest candidates were on Oct 7, so the errors against the star itself are somewhat low for Candidates 4 and 5.

## Does any candidate look weaker?

No candidate failed a check. Candidate 10 is not weakened by its neighbor. Candidate 3 remains the least secure: its change is the smallest (0.24 mag), where control stars are common, though its three Oct 7 exposures per filter and F062 agree. The chance of one fake among the changes of 0.5 mag or more is not zero (about 0.7 expected in 16), but such a fake would come from a single bad exposure, and each candidate's change is seen in independent exposures in at least two filters with a clean, centered difference image.

The larger concern is the rest of the 92-star short list at 0.3 to 0.5 mag, which should not be quoted as 92 real variables.
