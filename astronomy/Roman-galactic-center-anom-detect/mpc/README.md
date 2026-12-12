# MPC submission: known asteroids in Roman programs 1054 and 1083

Files:
- `roman_known_asteroids.psv`: ADES report, pipe-separated (PSV) format. 5,434 positions of 788 known asteroids (769 numbered):
  - Program 1054 (Galactic Center, 60 s exposures): 1,736 positions of 738 objects, Oct 7, 12 and 19-20, 2026.
  - Program 1083 plan 1 (dataset K, ecliptic field RA 303 Dec -20, 294 s exposures): 3,698 positions of 50 objects, Sep 30 to Oct 1, 2026 (F146, F106, F158). Built by analysis/25_k_known.py; 52 of 58 predicted objects matched.
- `roman_known_asteroids.xml`: the same report in ADES XML. It passes the official `submit.xsd` schema (IAU-ADES/ADES-Master, checked 2026-12-12).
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

- 2026-12-11: MPC get-obs for 25 random objects from this report: none has code 289 observations, and only 1 has any observation since 2026-10-01. The report is still new data.
