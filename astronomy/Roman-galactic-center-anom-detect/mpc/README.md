# MPC submission: known asteroids in Roman programs 1054 and 1083

Files:
- `roman_known_asteroids.psv`: ADES report, pipe-separated (PSV) format. 5,434 positions of 788 known asteroids (769 numbered):
  - Program 1054 (Galactic Center, 60 s exposures): 1,736 positions of 738 objects, Oct 7, 12 and 19-20, 2026.
  - Program 1083 plan 1 (dataset K, ecliptic field RA 303 Dec -20, 294 s exposures): 3,698 positions of 50 objects, Sep 30 to Oct 1, 2026 (F146, F106, F158). Built by analysis/25_k_known.py; 52 of 58 predicted objects matched.
- `roman_known_asteroids.xml`: the same report in ADES XML. It passes the official `submit.xsd` schema (IAU-ADES/ADES-Master, checked 2026-12-12).
- `roman_1083_unidentified.psv` / `.xml`: 37 positions of 13 unidentified slow movers (Kuiper belt candidates K01-K05, K08, K26, K30-K33, K39, K40 from analysis/24 and 27), tracklet ids RK01 etc. One position per filter block (F146, F106, F158), each a PSF fit on a stack of 24-48 frames along the object's track, at the mean frame time, ADES note K (stacked image). The three positions of each object lie on a straight line within 0.01-0.15". F106 AB 23.4-26.4 (V roughly 24-27). Schema valid 2026-12-12. Submit separately from the known-object report, after the program code question is settled.
  - MPChecker (2026-12-12, code 500, 10' radius, V < 30) finds no known object matching any of them. The only known distant object nearby is TNO 2020 KO54 (28-day arc in 2020, JPL 3-sigma along-track uncertainty ~21 deg). K08 matches its motion and links to the 2020 data at the noise level (a 39.7, e 0.27), but is 0.6-1.3 mag fainter than predicted, and three fainter candidates link equally well; prior chance it is in the field ~5%. Not claimed; the MPC can test the link once these are submitted.
- Replaces `roman_1054_known_asteroids.*` (2026-12-10); the 1054 rows are unchanged apart from 0.01 s time and 0.001" rms rounding.

Selection: catalog match within 0.3" of the Roman-centric JPL prediction, catalog flags 0, no static source within 0.5" in a control exposure, signal-to-noise above 5. Offsets from the JPL predictions: median 0.105", 90% under 0.21".

Spacecraft position: JPL Horizons, target -211 (Roman), geocentric, ICRF, km, at mid-exposure (UTC converted to TDB for the query).

Uncertainty: rmsRA = rmsDec = sqrt(0.10^2 + (0.15/SNR)^2) arcsec.

## Before submitting

1. Fill the header placeholders: `[SUBMITTER NAME, POSTAL ADDRESS]`, `[MEASURER NAME]`, `[OBSERVERS]`. For archival data the observers are usually the facility team, for example "Roman Space Telescope commissioning team"; ask the MPC what they want.
2. Reference catalog: confirmed 2026-12-11. The cal files were made by romancal 1.2.0 with tweakreg COMPLETE, and that version's TweakRegStep default `abs_refcat` is `GAIADR3_S3` (Gaia DR3), so `astCat` Gaia3 stands. Only an explicit pipeline override would change this.
3. Get a program code from the MPC (one-time). Add `! prog XX` handling as the MPC instructs, then regenerate the XML.
4. Code 289 is listed as a satellite observatory with two-line observations, so check with the MPC that ADES `sys/ctr/pos1-3` (ICRF_KM, ctr 399) is the format they want for Roman.
5. `mode` is CCD. Roman's detectors are HgCdTe with CMOS readout; ask whether the MPC prefers CMO.
6. Ask the MPC whether they want the Roman filter photometry. It is left out for now: there is no ADES band code for Roman filters.
7. Program 1083 gives a median 78 positions per object over 8 hours (one every 5 minutes, no dithering). Ask the MPC whether to thin these (for example a few per filter block); `out/mpc_obs_selected_K.csv` has all rows to choose from.

## Draft request to the MPC

Send through the MPC Jira helpdesk, https://mpc-service.atlassian.net/servicedesk/customer/portals (needs a free Atlassian account). The MPC contact page says all requests go only through the helpdesk; there is no email address for this. One ticket per issue.

Code 289 already has one program code: `289 0 T. Barclay` (MPC ProgramCodes.txt, checked 2026-12-10), likely the Roman team. Hubble (code 250) has codes 1 to 7 for independent observers, so a separate code for archival measurements is normal.

Subject: Program code request: archival Roman (code 289) astrometry of known asteroids

> Hello,
>
> I have measured positions of known minor planets in the public Nancy Grace Roman Space Telescope commissioning data (MAST program 1054, Galactic Center field, October 7 to 20, 2026, and program 1083, an ecliptic field, September 30 to October 1). The set has 5,434 positions of 788 known objects, measured from the romancal level 2 source catalogs, with the spacecraft's geocentric position from JPL Horizons (ID -211) for each observation. Your database shows no code 289 observations for the objects I checked, and many of them have no other observations since October 1.
>
> I see code 289 has program code 0 (T. Barclay). If the Roman team already plans to report these observations, please tell me and I will not duplicate them. Otherwise I would like a program code to submit these, and confirmation of the preferred format for code 289 (ADES with sys ICRF_KM, ctr 399). The report validates against submit.xsd. I can also include photometry in the Roman filters (F062 to F213, AB magnitudes) if useful.
>
> [NAME]
> [CONTACT]

## Status checks

- 2026-12-12: no reply yet from the MPC on the program code request.
- 2026-12-13: still no reply. Code 289 is not on the SARC archive list, so the MPC also wants an email to the SARC Committee (see the draft below; sent by Rob by 2026-12-14). Singletons counted: 410 positions of 394 objects.


- 2026-12-11: MPC get-obs for 25 random objects from this report: none has code 289 observations, and only 1 has any observation since 2026-10-01. The report is still new data.

## Draft email to the SARC Committee (2026-12-13)

To: sarc_committee@googlegroups.com
Code 289 is not on the SARC archive list; for unlisted archives the MPC asks for a Jira ticket AND an email to this address. SARC members are volunteers; replies can be slow.

Subject: SARC verification request: archival Roman (code 289) astrometry from MAST, programs 1054 and 1083

> Hello,
>
> I am asking for one-time SARC verification and a program code to submit archival astrometry from the Nancy Grace Roman Space Telescope (observatory code 289). Roman is not on the SARC archive list, so I have also opened MPC Jira ticket MPCHLP-7399.
>
> Data: public Roman commissioning images from MAST.
> - Program 1054 (Galactic Center field, 60 s exposures), October 7, 12 and 19-20, 2026.
> - Program 1083 plan 1 (ecliptic field near RA 303, Dec -20, 294 s exposures), September 30 to October 1, 2026.
>
> Report 1, known objects: 5,434 positions of 788 known minor planets (769 numbered).
> - Positions come from the romancal 1.2.0 level 2 source catalogs, astrometrically calibrated to Gaia DR3.
> - Selection: match within 0.3" of the Roman-centric JPL prediction, no static source within 0.5" in a control exposure, signal-to-noise above 5. Offsets from JPL predictions: median 0.105", 90% under 0.21".
> - Spacecraft position: JPL Horizons (ID -211), geocentric, ICRF, at mid-exposure.
> - Format: ADES XML, validated against submit.xsd, with sys ICRF_KM and ctr 399.
> - Spot checks with the MPC observations API show no code 289 observations for these objects. Of 25 random objects, only 1 has any observation since October 1.
>
> Report 2, unidentified objects: 37 positions of 13 slow-moving objects in program 1083. They are likely Kuiper belt objects at about 40 to 46 AU, F106 AB 23.4 to 26.4. Each position is a fit on a stack of 24 to 48 frames along the object's track (ADES note K). There are three positions per object, one per filter block, spread over about 11 hours on one night. All three lie on a straight line within 0.01 to 0.15". MPChecker finds no known object matching any of them.
>
> Singletons: 410 of the 5,434 known-object positions (394 objects; all but one in program 1054) are single detections, with no other detection within six hours, and the Kuiper belt candidates have one stacked position per filter block. If singletons need separate approval, I am asking for it here. If you prefer, I can drop the singletons from the known-object report.
>
> Questions:
> 1. Code 289 already has program code 0 (T. Barclay), likely the Roman team. If they plan to report these data, I will not duplicate them.
> 2. Is ADES with spacecraft position (ICRF_KM, ctr 399) the right format for code 289?
> 3. mode: CCD or CMO? Roman's detectors are HgCdTe with CMOS readout.
> 4. Program 1083 gives a median of 78 positions per object over 8 hours. Should I thin these, for example to a few per filter block?
> 5. Do you want photometry in the Roman filters? ADES has no band code for them yet.
>
> I can send the files or a sample for review.
>
> [NAME]
> [CONTACT]
