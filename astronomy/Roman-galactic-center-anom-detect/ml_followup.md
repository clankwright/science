# Microlensing candidates 2, 3, 5: follow-up

Status 2026-12-13. Method and photometry are in `NOTES.md` (sections dated 2026-12-11) and `analysis/22_ml_vet.py`, `23_ml_jdates.py`, `29_ml_followup.py`.

## Candidates

| | RA, Dec (deg) | l, b (deg) | Roman flux vs Oct 7 (Oct 12 / Oct 19-20) | Other dates | Brightness |
|---|---|---|---|---|---|
| 2 | 265.60401, -28.25924 | 0.208, +0.954 | x1.22 / x2.05 (accelerating) | none | F213 15.2; Gaia G 20.0; VVV Ks 14.09 |
| 3 | 267.65977, -30.27733 | 359.415, -1.627 | x1.36 / x1.71 (slowing) | Sep 30: x0.78 | F213 17.4; VVV Ks 16.56; not in Gaia |
| 5 | 268.68558, -29.54384 | 0.499, -2.020 | x1.11 / x1.26 | none | F062 19.8; VVV match uncertain |

All are achromatic from 0.6 to 2.1 um within 0.02 to 0.03 mag on Oct 7 and Oct 19-20 and quiet in VVV VIRAC2 (2010-2019). Gaia: see the 2026-12-14 section (cand2 flagged VARIABLE in DR4 but no brightening above 0.13 mag).

## Checks done 2026-12-13 (`analysis/29_ml_followup.py`)

- **2026 event lists:** about 950 OGLE EWS events (no change since Dec 11) and 2,248 KMTNet events (was 1,319 on Dec 11). The nearest event is 4' to 16' away. Not alerted.
- **Known objects and variables:** nothing within 2-5" in SIMBAD, VSX (includes OGLE variables), Gaia DR3 variability or 2MASS. CDS Strasbourg is still down (404); the Harvard and CfA mirrors work.
- **Later Roman data:** none in MAST after Oct 20 for any candidate. The Sep 15-16 (program 1054 plan 1) sky-cell mosaics that MAST lists near candidate 3 have no pixels at its position; the sky-cell outline is larger than the data.

## Who can supply photometry

- **KMTNet:** its 2026 data are proprietary until July 1, 2027. Its policy gives no data for events KMTNet did not find with its own algorithm, unless there is an agreement, and gives light curves only in exchange for co-authorship. The 2026 EventFinder results are not public. No contact address is printed on kmtnet.kasi.re.kr/ulens. A request has to be a collaboration offer.
- **OGLE:** Andrzej Udalski, udalski@astrouw.edu.pl. The address comes from a 2004 OGLE paper and is not verified as current. Candidate 2 (b +0.95, very high extinction) may lie outside OGLE-IV fields.
- **MOA:** the 2026 alert page URL from earlier years returns 404. Not checked further.

## Email to OGLE (sent by Rob, by 2026-12-13; no reply yet)

To: udalski@astrouw.edu.pl
Subject: Three possible microlensing events in Roman commissioning data, October 2026: OGLE photometry?

> Dear Professor Udalski,
>
> I have been analyzing the public Nancy Grace Roman Space Telescope commissioning images of the Galactic bulge (MAST program 1054). They cover Oct 7, 12 and 19-20, 2026, and Sep 30 for one field. Three stars brighten achromatically from 0.6 to 2.1 micron, with single-lens fits much better than a constant. None is in the 2026 OGLE EWS or KMTNet alert lists, and all were quiet in Gaia DR3 and VVV (2010-2019).
>
> - RA 265.60401, Dec -28.25924 (l 0.21, b +0.95): x1.22 on Oct 12 and x2.05 on Oct 20 relative to Oct 7, still rising. Gaia G 20.0.
> - RA 267.65977, Dec -30.27733 (l -0.59, b -1.63): x0.78 Sep 30, x1.00 Oct 7, x1.36 Oct 12, x1.71 Oct 20. Peak near Oct 17 in the fit, loosely constrained.
> - RA 268.68558, Dec -29.54384 (l 0.50, b -2.02): x1.11 Oct 12, x1.27 Oct 20.
>
> Roman's three dates constrain the peak time and timescale only loosely. Do any of these positions fall in OGLE-IV fields, and would you be willing to share I-band photometry for August to November 2026? I would gladly share the Roman photometry and include OGLE as co-authors in any note.
>
> Best regards,
> [NAME]
> [CONTACT]

## Next

1. OGLE email sent (Rob, by 2026-12-13). Wait for a reply.
2. Decide whether to approach KMTNet now (co-authorship offer) or wait for their 2026 EventFinder.
3. Write a short research note (RNAAS) from the Roman data alone: three candidates, method, the two recovered KMTNet events as controls. The Roman data are public, so others can find these too.

## Research note draft (2026-12-13)

- `rnaas/note.tex` (AASTeX 7.0.1 since 2026-12-14; was 6.31 RNAAS) and `rnaas/fig1.pdf`/`.png` from `analysis/30_ml_note_fig.py`. Needs `aastex701.cls` to build.
- Numbering in the note: Candidate 1 = cand2, Candidate 2 = cand3, Candidate 3 = cand5.
- Fits (30_ml_note_fig.py, per date and filter means, 0.01 mag error floor): chi2 5.7 / 6.0 / 5.1 for 9 / 12 / 9 points vs constant 2334 / 4504 / 467. Peak: cand3 MJD 61330.0-61330.5 (Oct 17); cand2 61330.5-61344.5; cand5 61330-61359. Control KMT-2026-BLG-1867 fits (true t0 61301.9 inside the range); KMT-2026-BLG-2105 does not (fit 61323 vs true 61308.8; plan 3 filters disagree by 0.06 mag). Peak dates from Roman alone are not reliable; the note says so.
- Before submitting: fill name, ORCID, affiliation; decide whether to wait for OGLE.

## Gaia DR4 check (2026-12-13; DR4 live in the ESA archive, which is overloaded)

- **cand2 (note's Candidate 1): DR4 phot_variable_flag = VARIABLE** (source 4060582310662534784, G 20.06, 0.09" from Roman). vari_classifier_result: no best class; prob other 0.50, irregular (L) 0.34, ellipsoidal 0.09, microlensing 3e-5. Not in vari_microlensing. This conflicts with the note's "quiet" claim (based on DR3 scatter, 54th percentile). Fetch the DR4 epoch photometry (DataLink only, RETRIEVAL_TYPE=EPOCH_PHOTOMETRY; timed out today) and fix the note before submitting.
- cand3: no DR4 source within 1.4".
- cand5: in the DR4 crowded-field region SGR_I (crowded_field_source Gaia DR4 4056505343102003584, 0.07", no epoch photometry); gaia_source 4056505321741482880 at 0.07", G 20.13, variable flag NOT_AVAILABLE.
- 44 Gaia DR4 microlensing events (vari_microlensing, 2014-2020) lie in the Roman program 1054 footprint box.
- Dataset K asteroids 58170, 220677, 66213 are in DR4 sso_source without spin periods; 689346 is not.

## Gaia DR4 lens-resolution test (2026-12-13, analysis/31_gaia_ml_lens.py)

Question: can the Oct 7 Roman coadds (plan 3, F062 and F213) separate the lens and source of Gaia DR4 microlensing events that peaked 2015-2019?

- 48 DR4 events in the box; 29 had plan 3 coverage; 26 measured, 3 had no peak at the Gaia position.
- Coadd point spread function: FWHM 0.12-0.19" (about 3x diffraction).
- Targets vs comparison stars: median percentile 50 (FWHM), 48 (ellipticity), 64 (F062-F213 centroid offset). No population excess. 2-3 targets above the 95th percentile on each metric, about what chance gives.
- Injection detection rates (flux ratio 0.3 / 1.0): 40 mas 15% / 17%; 60 mas 20% / 25%; 90 mas 40% / 61%. The false-positive rate is about 10% (two metrics at the 95th percentile).
- Expected lens-source separations for bulge events 6-11 years after peak: about 30-60 mas.

Verdict: not feasible with the public L3 coadds. Separations of 30-60 mas are detected little better than chance. It would need point-spread-function fitting on the L2 exposures with an empirical PSF model, or later Roman epochs (larger separations). Parked.

## Note revision and checks (2026-12-14, analysis/48_gaia_dr4_ml_check.py)

**Gaia DR4 (ESA TAP and DataLink; epoch photometry now downloads with DATA_STRUCTURE=DATAMODEL_STANDARD, the old INDIVIDUAL value returns 500; DR3 has no epoch photometry for these stars).** Log: `out/gaia_ml/dr4_cands.txt`; light curves `out/gaia_ml/dr4_epoch_cand{2,5}.csv`, plot `out/gaia_ml/dr4_epoch.png`.
- cand2 (note's Candidate 1), source 4060582310662534784, G 20.06, 0.09" from Roman: flag VARIABLE (score 0.86). 67 G epochs, 2014-10-14 to 2019-10-12, 28 visits, median gap 41 d, largest 161 d. Robust scatter 0.05 mag; brightest point 0.13 mag above the median, none 0.2 mag above; 30-day bin medians within 0.04 mag. No microlensing-like brightening in the sampled times. Classifier: no best class (other 0.50, irregular 0.34); not in vari_microlensing or science_alerts.
- The VARIABLE flag is common there: 748 of 2,864 DR4 sources (26%) within 3' and G 19.56-20.56 are flagged VARIABLE, 622 POSSIBLE. Among the 1,369 with vari_summary, cand2's G scatter is at the 37th (std dev), 47th (MAD) and 49th (std dev over error) percentile, and its brightest-point excess at the 39th. Its flag reflects crowded-field scatter, not an outburst. Caveat: 28 visits with a 41-day median gap could miss a short event between visits.
- cand3 (Candidate 2): no DR4 gaia_source or crowded_field_source within 1.5".
- cand5 (Candidate 3): DR4 gaia_source 4056505321741482880 (G 20.13, 0.07") has only 2 epoch points (2017 Feb, Apr) and no variability flag; the crowded-field source (SGR_I, 11 observations) has no epoch photometry. The old note said "not in Gaia"; that was DR3 only. Fixed.

**Event lists and known variables re-checked 2026-12-14 (29_ml_followup.py, out/lc/followup_20261214):** OGLE EWS 952 events, KMTNet 2,248 (unchanged since Dec 13). Nearest events: cand2 16' (KMT-2026-BLG-1438), cand3 4.5' (KMT-2026-BLG-2124), cand5 4.1' (KMT-2026-BLG-1285). Nothing within 2-5" in SIMBAD, VSX, Gaia DR3 variability or 2MASS (CfA VizieR mirror confirmed working; CDS Strasbourg still 404). No Roman data after Oct 20.

**Number check of rnaas/note.tex (against out/lc/ml_vet_phot*.csv, ml_gold.csv and a rerun of 30_ml_note_fig.py; fits reproduce exactly):**
- cand5 Oct 20 flux is x1.26 (mean dm -0.250), not 1.27 (abstract, candidate list, and the table above). Fixed in the note.
- "Same in every filter within 0.02-0.03 mag on each date" was wrong for Oct 12: cand2's F106/F129/F158 values spread 0.10 mag (-0.27/-0.22/-0.17). Oct 7 and Oct 19-20 spreads are at most 0.024 mag. Note now says this.
- Selection wording: the code requires 5 sigma in at least two filters (not all three) plus measurement in all three. Fixed.
- "None within 4' of any event": nearest is 4.1', borderline. Now "the nearest event is 4' to 16' away".
- "Timescale and impact parameter unconstrained": cand3's ranges are tE 12-195 d, u0 0.013-0.36. Now "poorly constrained".
- "events that ground-based alert systems missed" softened to candidates "missing from the alert lists".
- All other numbers (coordinates, l and b, Oct 7 magnitudes, 1.22/2.05, 0.78/1.36/1.71, chi2 values, VVV values and percentiles, control-event fades, 14 gold, 12-18 exposures) match.

**Format (journals.aas.org/research-note-preparation-guidelines, 2026-12-14):** limit is 1,500 words including title, headers, captions, references and acknowledgments; abstract required, at most 150 words; one figure or table; AASTeX v7+ preferred. The note is about 1,260 words with placeholders (abstract about 120). Switched to `\documentclass{aastex701}` (AASTeX 7.0.1 has no RNAAS option and requires `\email` per author), added UAT keywords, acknowledgments (MAST, Gaia DPAC, ESO VVV), facilities, and the Gaia mission reference. Not compiled: no LaTeX install on this machine, and downloading a user-space engine was blocked.

**Placeholders left in note.tex:** `[ROB: ...]` name, ORCID, affiliation, email, MAST DOI, Gaia DR4 reference (no ADS entry yet), Roman facility keyword, data availability (Zenodo or on request), personal/OGLE acknowledgments. `[OGLE: ...]` paragraph after the fits: fill in or delete when OGLE replies.

## Prior public report of Candidate 1 (found 2026-12-19)

- Skydex (github.com/macrogrants/skydex, "the fastest way to report your astronomical findings"), finding `roman-j175114-290014-bulge-brightening-candidates`, discoverers @pmcao, Anna Cao, Alex Cao, discovered_date 2026-12-11; data on Zenodo 10.5281/zenodo.25146629 (published 2026-12-13). Thirteen achromatic bulge brightenings/fades in program 1054, VVV-quiet 2010-2019. Member `Roman J174224.96-281533.3` (B2_11_33_1755) is our cand2 = note's Candidate 1 (0.0" match, their F213 change -0.781, ours -0.78).
- Our cand3 and cand5 (note's Candidates 2 and 3) are not in their files (nearest positions 244-270", known KMT events).
- Their separate finding `roman-j174700-285411-microlensing-candidate` (S00200, RA 266.753121, Dec -28.903165, l 0.19 b -0.24): 1.8 mag achromatic rise and fall, peak near Oct 7, five dates. Not in our list.
- They also post program 1083 Kuiper belt findings, including `roman-1083-tnos-mpc-2026-12-10` (MPC submission). Check overlap with mpc/roman_1083_unidentified before any MPC report.
- Consequence: the note's title ("Three Unreported...") and Candidate 1 text must cite this prior report before submission.
- **Zenodo published, 2026-12-20:** record 25219101 public; same-day checks clean (Skydex repo and Zenodo, arXiv via web search, ATel to 18215).
