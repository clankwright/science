# Research Notes

Collected 2026-12-08, the day Roman commissioning data went public.

## Roman data availability

- First Images released 2026-12-07. Commissioning data products in MAST from 2026-12-08.
- Policy: all WFI science data public, no exclusive access period. L1 within 24 h of acquisition, L2 within 48 h.
- Available now: prompt products only. Imaging L1 (raw), L2 (calibrated), L3 (per-visit stacks), L4 (catalogs); spectroscopy L1-L2. L4 spectroscopic products expected from January 2027.
- Science operations start 2027-01-01. First coordinated data release (DR, with full mosaics) no earlier than late 2027, about six months after the needed observations finish.
- NASA's 28-field Galactic Center press mosaic (about 300 million stars, 12 billion pixels) was made with custom software that is not public. It is not downloadable; build mosaics from L2 with the mosaic pipeline.
- Only the 18 curated commissioning datasets (A-R) are recommended. Others "not recommended for use."

## Dataset B: Galactic Center and Bulge Region Imaging

- PIDs 910.3, 910.4, 910.5; PID 1054 is shared with Dataset J (252 of its 384 visits belong to B).
- 252 visits, 588 exposures, 60 s each, 9.8 h total, 2026-10-07 to 2026-10-20.
- CAR-910.3: 84 visits, 4.2 h, F062/F184/F213. CAR-910.4: 84 visits, 4.2 h, F106/F129/F158. CAR-910.5: 84 visits, 1.4 h, F062/F184/F213.
- 18 files per exposure (one per detector): 10,584 L1 files and 10,584 L2 files.
- L1 cube: (N resultants, 4096, 4096) per detector, ASDF format. N set by the MultiAccum table.
- Size: not published. Estimate 2-6 TB for L1 + L2 combined. L3 and L4 much smaller.
- Dataset J: GBTDS short time series of the bulge. Useful for prototyping microlensing / variability detection.

## Access

- MAST Roman search: https://mast.stsci.edu/search/ui/#/roman. Commissioning programs are hidden by default; select the "Commissioning" category or search by program ID.
- Python: `astroquery.mast.MastMissions(mission='roman')`, `query_criteria(..., program_category=['COM'])`, `get_product_list`, `filter_products(file_suffix='_cat')`, `get_product`. Needs astroquery >= 0.4.12.
- Example notebook on the Nexus: `references/roman_notebooks/content/notebooks/data_discovery_and_access/data_discovery_and_access.ipynb`.
- Public S3 `s3://stpubdata/roman/` holds only `crds` and `nexus` (OpenUniverse sims, SOC sims, TVAC ground tests). No commissioning science data; find files via MAST search.
- Outage 2026-12-08: the MAST Roman search API (`https://mast.stsci.edu/search/roman/api/v0.1/search`) hung for every query, from both the Nexus and outside, for several hours. The search UI page loaded fine. Retry later. STScI help desk (ticket INC0228855, 2026-12-08 15:31 EST): "MAST is currently experiencing heavy load for Roman queries"; web forms and Astroquery likely to time out or return internal server errors. Responding again (slowly, ~49 s for a small query) by 2026-12-09 00:54 UTC.

## Roman Research Nexus (STScI cloud JupyterHub)

- https://roman.science.stsci.edu, login with a MyST account. Individual accounts are immediate; team accounts need approval.
- Terms: research relevant to Roman science only. Commercializing the Nexus is not allowed. A commercial pipeline must pull data from MAST and run elsewhere.
- Small server: 2 vCPU, 16 GB RAM, no GPU, 0.126 credits/h. Medium: 8 vCPU, 64 GB, 0.504 credits/h. Larger and GPU servers are team-only.
- Individual credits: 30, refilled 1/day up to 30. About 238 h of Small or 60 h of Medium at full balance. Limits "generally not strictly enforced."
- Idle shutdown: 30 min with no kernels or terminals; idle kernels killed after 4 h (server stops about 4.5 h after a notebook is left open). A running cell counts as active; background terminal jobs may not.
- Storage: home on EFS, quota not stated. About 10 credits per TB-day (100 GB for a month is about 30 credits). Egress: 84 credits/TB. Ingress free.
- Platform images: RomanNexus-2026.3 (Dec 2026), 2026.2, RGES Nexus.

## Research direction

Most promising for an independent researcher: cross-match Roman Dataset B catalogs with VVV (2010-2015) for a 10-15 year baseline.

1. High proper motion: nearby brown dwarfs and cool stars hidden in the crowded plane.
2. Large changes VVV to Roman: eruptive YSOs, long-period variables, old novae, vanished stars (failed supernova candidates).
3. Fast variables within the 2-week Roman baseline.

Why: catalogs are small, the work is data science (matching, outlier scoring, vetting), and large teams focus on microlensing and cosmology. Risks: commissioning calibration issues and crowding produce most false positives; others will move quickly.

Reuse from [Gaia-light-curve-anom-detect](../Gaia-light-curve-anom-detect/): anomaly detection, cross-match, prioritization, VSX/SIMBAD vetting, submission templates (RNAAS, JAAVSO, VSX, ATel). TESS is unusable in this field; Gaia is sparse behind the dust; use VVV light curves for long-term history.

## Other Roman science (context)

- GBTDS: about 100 million bulge stars every 12-15 min; thousands of cold and free-floating planets via microlensing; on the order of 100,000 transiting planets.
- High Latitude Wide Area Survey: weak lensing and grism redshifts for dark energy. High Latitude Time Domain Survey: type Ia supernovae.
- Slitless grism and prism: spectra of every source in the field at once; overlaps in crowded fields need multiple roll angles to separate.
- Coronagraph: technology demonstration for direct planet imaging.

## Sources

- https://science.nasa.gov/missions/roman-space-telescope/nasas-roman-reveals-milky-way-heart-home-of-monster-black-hole/
- https://roman-docs.stsci.edu/roman-news-hub/roman-data-access-faq
- https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets
- https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets/image-mosaics-datasets
- https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products
- https://roman-docs.stsci.edu/data-handbook/wfi-data-levels-and-products/data-releases
- https://roman-docs.stsci.edu/data-handbook/accessing-wfi-data/the-roman-archive-in-mast
- https://roman-docs.stsci.edu/data-handbook/roman-research-nexus/compute-resources
- https://roman-docs.stsci.edu/data-handbook/roman-research-nexus/accounts-and-credit-allocations
- https://roman-docs.stsci.edu/data-handbook/roman-research-nexus/storage-resources
- https://roman.science.stsci.edu/hub/static/external/terms_and_conditions.html

## Low-competition ideas (brainstorm, 2026-12-08)

Checked against literature and Roman Cycle 1 approved programs. Unverified against actual MAST products; confirm footprints, filters, and MA tables first.

Already covered by others (skip): NEO streaks (Cycle 1 program 19035); free-floating planet vs flare anomaly scores (19059); asteroids, KBOs, exocomets in bulge fields (19019, 19027); GC stellar populations and extinction (19078, 19008); flares in ramps (arXiv:2307.05806, Howard group); cosmic-ray rate as space-weather monitor (done for JWST by Rauscher and Fixsen, arXiv:2602.02134; Rauscher works on Roman detectors); pipeline jump detection, 1/f noise.

Ranked:

1. **Star-shaped "cosmic rays"**: jump-flagged pixel clusters in L2 data-quality arrays that are PSF-shaped and sit on catalog stars are real sub-exposure brightness changes (flares, eclipse ingress, accretion flicker) that the pipeline discards. One visit first; full Dataset B about 2 weeks on the Small server. A false-flag rate is publishable even with no events. Feeds automated event detection.
2. **Paschen-alpha excess from F184**: F184 contains Pa-alpha (1.875 um). F184 vs continuum from F129/F158/F213 flags emission-line stars (Wolf-Rayet, LBVs). Dataset B includes F184 (CAR-910.3, 910.5). Validate on Dong et al. 2011 HST Pa-alpha emitters (arXiv:0911.2226), then list new candidates outside the HST footprint. Catalogs only, about 2 days.
3. **Chandra GC X-ray counterparts at 0.1 arcsec**: redo Mauerhan 2009 (9,017 sources matched to seeing-limited 2MASS/SIRIUS). Split blends, 6-band colors, 2-week variability, CV candidates. Catalogs only.
4. **Persistence ghosts in L4 catalogs**: faint unmatched sources at positions of saturated stars in the previous exposure. Contamination rate and flag list. Catalogs only.
5. **Gum 31 third epoch**: HST 2006, JWST 2022, Roman 2026 proper motions of Herbig-Haro knots in the Cosmic Cliffs (Reiter 2022). Check footprint covers NGC 3324.
6. Long shots: old bulge nova counterparts (few in footprint), OH/IR maser counterparts (saturation), Fornax A radio-source hosts (DES already covers), compressibility as detector health, other L2 spacecraft in field.

Suggested order: start #2 (fast, catalogs) while building #1 (L1/L2 processing); #3 and #4 reuse the same cross-match code.

## Debate outcome (2026-12-08): agreed top 3

Two independent reviews debated the list above over two rounds. Corrections from the debate: program 19019 covers only GBTDS KBOs/Trojans/Planet 9 and 19027 is exocomets, so main-belt asteroids in commissioning data are unclaimed. Roman cosmic-ray rate is unpublished but Rauscher and Fixsen (Goddard) project it in arXiv:2602.02134 and have a Roman paper in prep; dropped.

1. **Real brightenings hidden in jump flags** (merged with persistence artifacts).
   - Stage 1, Dataset B L2: confirm the jump bit exists in the public DQ array. Compute jump-flag rate within 2 px of unsaturated catalog stars vs off-star pixels, by magnitude. Go if on-star excess exceeds the geometric cosmic-ray expectation. Classify the excess: real brightening vs charge spill / persistence.
   - Stage 2, L1 cutouts of flagged stars only (later Dataset J): a cosmic ray is a one-time step with unchanged slope; a real brightening raises the slope in later resultants with PSF-consistent flux ratios. Spatial shape alone fails (CR footprint ~7 px > F213 PSF ~2 px). Needs >= 6 resultants; bright stars only.
   - If the DQ jump bit is missing: go straight to stage 2 on one detector.
2. **Known main-belt asteroids in Dataset B.** GC near quadrature in October: ~0.1-0.25 arcsec/min, <= 2 px trailing in 60 s. Day 1: SkyBoT for one visit's epoch and footprint, match predicted positions to the L4 catalog within 1 arcsec. Go if most known asteroids above the catalog limit are recovered in >= 2 filters. Check whether Roman has an MPC observatory code. No-go fallback: short note on moving-source loss in the pipeline. Move fast: the 19035 lead could pivot to the main belt.
3. **Pa-alpha excess in F184.** Day 1: overlay the Dataset B footprint on the HST Pa-alpha mosaic (Wang 2010). On one 910.3 detector plot F184-F213 vs F158-F213 with a reddening-aware continuum. Go if >= half of Dong's known emitters inside the overlap are recovered, and >= 30% of outliers are new. Per candidate: excess in both 910.3 and 910.5, F213 stable between them. Miras give a deficit, not an excess.

Dropped: particle monitor, Gum 31 HH motions (Reiter group), Chandra counterparts (incremental), novae and masers (dead ends), Fornax A (DES), Isolation Forest on crowded catalogs (blends), compressibility, L2 spacecraft. Persistence ghosts become a by-product flag list of #1.

## Day-1 checks (2026-12-09, Roman Research Nexus, kernel RomanNexus-2026.3)

Data facts found:
- Dataset B is MAST **program 1054** (not 910; 910 is the commissioning activity number). Execution plans 3, 4, 5 = CAR-910.3/.4/.5; plans 1-2 are Dataset J (F146/F087/F213, MA table IM_66_6_V2).
- Plan 3: 2026-10-07 19:34 to 10-08 02:58, F062/F184/F213. Plan 4: 2026-10-12 00:31-08:18, F106/F129/F158. Plan 5: 2026-10-19 22:08 to 10-20 01:04, F062/F184/F213. 252 exposures per detector per plan (plan 5: 84), 4,536 detector-exposures in plan 3.
- Footprint about RA 264.9-269.0, Dec -31.0 to -27.3 (l=0.13, b=-0.52 center; ecliptic latitude -5.7). Each pointing visited 3 times per plan (once per filter) over about 5 hours.
- MA table IM_60_5: **5 resultants**, frame time 3.16 s, 60.09 s exposure.
- File sizes per detector-exposure: uncal 171 MB, cal 206 MB, cat 22 MB (Parquet), segm 70 MB. Dataset B total about 5 TB; catalogs alone about 230 GB.
- Catalog: about 49,000 sources per detector-exposure in F213, kron_abmag limit about 20. Columns include PSF and aperture fluxes, kron_abmag, sharpness, roundness, flags, dust_ebv.
- Use kernel `romannexus-2026.3` (default python3 kernel lacks roman_datamodels). `MastMissions.get_product` fails on .parquet in astroquery 0.4.12; use `get_cloud_uri_map(fn)` + HTTP GET.
- Roman ephemeris: JPL Horizons spacecraft ID **-211**; use `location='500@-211'`. Geocentric (SkyBoT code 500) positions of main-belt asteroids are off by 3-13 arcmin from Roman.

Results:
1. Idea 1 (hidden brightenings): **stage 1 fails.** Public L2 DQ has JUMP_DET (bit 4) set on 0 pixels; no jump step in cal_step (romancal 1.2.0 handles jumps inside ramp fitting). Only 5 resultants (plan assumed >= 6). Any version must start from L1 ramps with own jump detection; weaker than planned.
2. Idea 2 (asteroids): **go.** Plan 3, 40 brightest SkyBoT objects (V<20.5 of 3,729 known in a 2.8 deg cone), Roman-centric Horizons ephemerides: 17 objects fell in the footprint, 109 predicted detections. All 17 recovered (match < 0.3 arcsec and no source at that position in a later exposure); 12 in >= 2 filters; 65/109 detections recovered. By filter: F062 30/34, F184 17/38, F213 18/37 (crowding in the infrared). Median offset 0.12 arcsec. Median catalog mag minus V: F062 -0.22, F184 -0.24, F213 -0.41. Pipeline keeps moving sources. MPC observatory code for Roman: **289** (MPC obscodes API).
3. Idea 3 (Pa-alpha): footprint passes (about 3.3 x 3.3 deg, 11 deg2, measured from the plan 3 and 5 catalogs on 2026-12-14; vs HST 0.65 x 0.25 deg). Recovery test on Dong et al. emitters not yet run.
Working files on the Nexus: /home/jovyan/work/roman_gc/ (observation tables, asteroid predictions and matches, cached catalogs).

## Asteroids: full known-object run and new-object search (2026-12-09)

Known asteroids (pipeline/02_known_asteroids.py, all three plans, SkyBoT V < 22, Roman-centric Horizons):
- 956 known objects predicted in the footprint, 6,476 predicted detections. Recovered 777 objects, 1,977 detections (match < 0.3", no counterpart > 0.5 h away). 130 objects in >= 2 plans, 6 in all 3, 112 with >= 5 detections. Median offset 0.10", 90% within 0.21".
- Recovery per detection by V: <= 18: 77%; 18-19: 55%; 19-22: 27-35%. By filter: F062 ~85%, F106 50%, F129 30%, F158 10%, F184/F213 3-5% (crowding).
- Types: main belt almost all; 17 Mars-crosser, 16 Hungaria, 15 Cybele, 5 NEA detections (3 Apollo, 2 Amor).
- False-match test (analysis/03_false_match.py, predictions shifted 3"): false hit rate 1.9% overall, 5.5% in F062 (unflagged cosmic rays make one-off sources the control check cannot reject). With match < 0.2" and ellipticity > 0.2: 0.25% (F062 0.5%), 694 objects kept.
- Trailed asteroids are measurably elongated in the catalog: median ellipticity 0.44, roundness1 about -1.45, semimajor 0.19-0.20" in F062 (stars and chance matches: ellipticity 0.12, roundness1 about 0). Motion of main-belt objects here: PA 77-90 deg (eastward), 0.7-0.9"/min.
- A few catalog files are missing on MAST (404 from retrieve_product), e.g. r0105403008001001025_0001_wfi16_f184.

Exposure pattern (analysis/05_coverage.py): plan 3 visits each sky spot at t = 0, 2.5, 5 h in F062, F184, F213 (one filter per visit), each visit 2-3 dithered exposures 1.6-9 min apart. Plan 4 the same with F106, F129, F158. Plan 5 only 3 single exposures about 2 h apart (no same-filter pairs). Dither offsets 120-550".

New-object search (analysis/06_tracklets.py, run by 08_run_search.py): pair same-filter exposures 0.6-12 min apart; non-static elongated sources with matching trail direction and trail length; vetoes; forced photometry; third-exposure check. Pilot on 60 pairs of plan 3 F062, lessons:
- Raw pairing of non-static sources gives about 2,300 false tracklets per pair. Shape cuts (ellipticity, roundness1, trail length vs rate, trail direction) cut this to about 1 per pair.
- Most survivors were **diffraction spikes** of saturated stars (spike fragments are elongated radially and shift between exposures). Veto: saturated or masked pixel blobs in the DQ array within 0.12" x npix (capped 10") of the candidate; catalog bright-star alignment veto helps a little.
- **Forced photometry** at both positions in both cal images is decisive: real movers fade at position 1 and appear at position 2 (known: 19-52 sigma, flux ratio 0.9-1.1); blends and spikes do not.
- Remaining false pairs are one-off transients (likely cosmic rays) paired by chance; they fail the **third-exposure** forced photometry check (all 7 pilot cases < 1.5 sigma).
- Requiring the strict shape tests in only one of the two detections raised known-object recovery from 2/5 to 3/4 measurable in the pilot (blends spoil one detection's shape).
- Pilot result: no new objects in 60 pairs.

Tools: tools/nexus_run.py runs code in the Nexus kernel from the local machine using a signed-in Firefox profile's cookies (no stored credentials). tools/nexus_put.sh uploads a file; tools/nexus_png.sh fetches a plot.

MPC reporting: archival submissions from a public archive need one-time approval by the MPC's SARC committee and a program code (MPC newsletter, Sept 2025); submit in ADES format. No public sign of STScI or the Roman team reporting commissioning astrometry yet.

### Search results, plan 3 F062 (2026-12-09, preliminary)
- 4,869 exposure pairs, 57,137 raw tracklets; 25,452 after spike/saturation vetoes; 2,364 pass forced photometry (305 known-asteroid tracklets of 197 objects, 2,059 unlabeled).
- Third-exposure check (forced photometry at the predicted position in another same-visit exposure): known 186/191 confirmed (97%); unlabeled 396/1,353 confirmed, 957 fail (chance pairs, mostly cosmic rays).
- Identification against all known objects (SkyBoT 3 epochs, no V cut, converted to Roman-centric with Horizons -211; 100% agreement on known labels, median 0.1"): third-confirmed = 206 objects, 178 known (V up to 24.4), 28 unidentified groups.
- Targeted check (SkyBoT cone 30' at each candidate's own time, Roman-centric): all 28 have no known object within 60" (method recovers known objects at 0.05-0.11"). SkyBoT ignores location code 289 (returns geocentric).
- Artifacts among them: long static streaks (scattered light or spikes of stars off the image) give fake motion along the streak (#43242, #21235). New streak veto catches some (1 known falsely flagged of 186). 26 candidates remain.
- Five are bright (F062 20.1-21.1) and confirmed in three exposures. Hypothesis: ground surveys are incomplete in the dense Galactic plane, so Roman finds brighter unknown asteroids here than elsewhere.
- Still to do: L1 jump (cosmic-ray) check on the candidates, linking across plans 3/4/5 for orbits, MPC check before any claim.
- MAST presigned links expire after about 4 s (X-Amz-Expires=4): lazy range reads fail with 403. Download whole files in one request.
- Cosmic-ray rule from own L1 jumps, tuned on the full plan 3 run: "jumps in a single interval" alone flagged 34% of known asteroids (real objects whose trail lies inside the 44 s interval). Tuned rule (jumps.cr_rule): single interval at both detections AND (different intervals OR max jump significance / sqrt(source flux) > 3): flags 1% of known, 6% of third-confirmed unknowns, 81% of unconfirmed unknowns. Apply only to candidates without a third exposure (three collinear detections cannot be cosmic rays).
- Plan 3 F062 candidate list (plan3_F062_candidates_all.csv on the Nexus): 716 surviving unlabeled tracklets, 575 identified as known objects (no V cut), 141 unidentified: tier A (three exposures) 26 objects / 47 tracklets; tier B (two exposures, passes CR rule) 94. Tier A F062 mags: 4 brighter than 21, 2 at 21-22, 2 at 22-23, 16 at 23-24, 2 at 24-25. Tier B: 60% have asteroid-like PA 60-120.
- Cross-night linking (analysis/11_link.py, statistical ranging + two-body propagation + least-squares orbit fit). Validation on known asteroids, plan 3 F062 -> plan 4 (5 days): 46 objects in both; correct link found for 32 (all ranked best), 2 false links; misses are mostly objects whose plan 4 pseudo-tracklet is missing or very short. Position match within 30" (median 4").
- Two-night orbits are poorly constrained in distance: an unconstrained fit gives hyperbolic/nonsense orbits with rms 0.01" (the data cannot tell). With a main-belt prior (a 1.7-4.5 AU, e < 0.35, weak pull to e 0.12): 7-day prediction error vs Horizons median 53", 90% 140", max 222" on 16 objects. Good enough to search plan 5 within about 4' per object; not good enough for MPC orbits on its own.
- 2026-12-09 server loss: the Nexus server stopped at about 17:15 (likely out of memory: the search's ~8 GB plus a whole-bucket S3 listing in a second kernel). /home/jovyan/work is NOT persistent; it was wiped. The persistent home is /home/landonmutch (EFS). Now /home/jovyan/work/roman_gc is a symlink to /home/landonmutch/roman_gc; recreate the symlink after every server restart. Lost: plan 4 F106 pairing and 3,200/5,345 vetted pairs, catalog caches. Plan 3 results survived as local copies in out/nexus_sync.
- Restart from the command line: POST /hub/spawn/landonmutch with _xsrf, profile=landonmutch, image1, small; then tools/nexus_run.refresh_user_cookie() for the new per-server cookie (saved to ~/.cache/nexus_cookies.json, mode 600).
- Public AWS copy of the data: s3://stpubdata/roman/public/1054/{L2,L3,L4} (anonymous; also mounted at /s3/stpubdata on the Nexus). L1 (uncal) is not there. tk.fetch() now tries S3 first: catalogs download about 10x faster than via MAST.
- MAST query for exposure tables: query per detector (program=1054, execution_plan=N, detector=WFIxx); a whole-plan query hits the 6000-row limit with other products and returns no IM_60_5 rows.
- 2026-12-10 MPC check: code 289 = Nancy Grace Roman Space Telescope, type "satellite", two-line observations (observer position required), first date 2026-01-01. MPC get-obs API: 0 code-289 observations in 24 of the 848 recovered known objects (4 hand-picked, 20 random). Nobody has reported Roman astrometry for this field yet. 18 of the 20 random objects have no observations from anywhere since 2026-10-01; 8 were last observed in 2025.
- 2026-12-10 line veto (`line_veto` in analysis/06_tracklets.py): plan 4 tier A was mostly long straight streaks present in both exposures but shifted sideways between dithers, so the fake motion angle differs from the streak angle and streak_veto/spike_veto miss them (see out/plan4_spikes_wide.png). New test: strongest straight bright line through each detection at any angle (fraction of 0.5" bins on both sides above background + 1 MAD); flag when both detections score >= 0.65 at angles within 15 deg. Real movers score 0.03-0.66 (crowding). Results, tier A unknown objects before -> after: plan 3 F062 26 -> 25, plan 4 F106 25 -> 7 (incl. #64967, on spikes of two saturated stars, not caught), plan 4 F129 11 -> 2. Tier B: 94 -> 87, 54 -> 28, 38 -> 18. Columns line, line_fA/fB, line_thA/thB added to plan{3,4}_*_candidates_all.csv on the Nexus; originals kept as *.pre_line.csv.
- Every "known" tracklet the line veto flagged (1 in plan 3, 8 in plan 4 F106) was matched 17-55" from the SkyBoT position (true matches: median 0.1"). The identification step accepts far matches; those "known" labels are streaks. Tighten id_sep (for example < 2") before using known counts. The MPC report is unaffected (catalog matches within 0.3").

## Full-resolution blink viewer and video (2026-12-10)

- analysis/14_viewer_pilot.py: one area = the 18-detector footprint of exposure r0105403003001001011_0001 (plan 3 F062, around candidate #29330), 29,440 x 24,576 px TAN grid at 0.11"/px; 11 exposures within +-20 min (126 detector images) reprojected (coarse gwcs inverse grid + bilinear), asinh stretch, Leaflet tile pyramid (37,592 JPEG tiles, 589 MB). Measured 5.2-6.1 s per detector image, 11 min per area on the small server. Pixels the pipeline left empty are drawn black as is (value 1); off-detector is 0.
- analysis/15_blink_video.py: MP4 at 3440x1440 native resolution, 145 windows. Each window: gaps filled with the median of the other exposures (dimmed, blue tint) so gaps do not jump; exposures grouped by coverage (Jaccard >= 0.8), each group blinks twice in time order. v3: 4.3 min, 526 MB. Download via /user/landonmutch/files/roman_gc/<file> (70 s for 724 MB). imageio_ffmpeg provides ffmpeg on the Nexus.
- Whole dataset estimate from the pilot: 10,584 detector images x ~5.5 s = ~16 h on the small server (~2 credits); ~80 areas, ~6 h of video, ~40-60 GB.
- viewer/index.html: Leaflet blink viewer for the tiles (frames, class toggles, RA/Dec readout). Not used yet; Rob wanted video.

## Things seen in the video (2026-12-10)

- Correction: the "cosmic-ray shower" (011_0001 wfi13, out/patch_check.png) is a fixed hot-pixel cluster on detector 13 (593 pixels flagged HOT, same pixels bright in every exposure); it seemed transient only because dithers move that sky onto other detectors.
- Snowball: round 3" masked disk (empty rim, DO_NOT_USE core), one exposure only (011_0002 wfi03) (out/snowball_check.png).
- Large circular masked detector defect with a bright rim (window 50); curved masked tracks (low-energy particles).
- Real nebulosity, fixed on the sky in three dithers: RA 267.606, Dec -28.888 (l 0.58, b -0.88), diffuse patch with diagonal filaments. SIMBAD lookup failed (TAP 404, script service 404) on 2026-12-10; retry.
- Parallel movers #28204 (mag 23.6, 0.77"/min, PA 92) and #28208 (24.2, 0.60"/min, PA 82), 60" apart: shifts scale with time, not with dither offsets (406" vs 718"), so real motion, not ghosts of the nearby bright star. Most likely two unrelated main-belt asteroids.
- Clustered vetoed tracklets (#28872, #29024) start on one transient in 011_0001 and pair with unrelated sources in two later exposures; both fail the third-exposure check.
- Fast streaks: several in exposure 011_0003. Read pattern IM_60_5 = resultants [1],[2],[14-18],[19], frame time 3.16 s (charge windows ~0-6 s, 6-50 s, 50-60 s). 22" streak (wfi06, PA 76): charge in the 50-60 s window (if a mover, >= 2"/s). 51" streak (wfi02, PA 310): bright 10" head (S/N 25-76, saturating knot), faint dashes, a 10" gap, another knot; charge in the 6-50 s window. Streak pixels carry no JUMP_DET flag. No known asteroid within 2 deg moves faster than ~4"/min. Gaps along a straight track argue against a grazing cosmic ray (continuous deposition); sharpness implies > a few thousand km if optical. Open: tumbling debris / fast NEO / grazing CR.
- analysis/16_streaks.py: template-difference + Hough streak finder on the pilot tiles, with ramp timing per streak. 351 hits, mostly star residuals (steady-light timing ~1.13); needs a stricter filter. Some long streaks are instantaneous (all charge in one window, S/N 150-500): cosmic-ray-like. 17 steady-light streak hits in 011_0001 near RA 267.23, Dec -28.90: unexplained.

## Re-link with cleaned lists (2026-12-10, analysis/18_relink.py)

- Known-asteroid rule tightened: known if SkyBoT match <= 2", or <= 15" with predicted-vs-measured motion residual <= 0.2". Far matches (15-60") are now unknown.
- Clean unknowns (no line flag, not known): plan 3 F062 161 (57 tier A); plan 4 F106+F129 71 (12 tier A).
- Real run: 1 link, the same one as before (plan 3 #46364-type tracklet index 511 -> plan 4 F106 index 33; a 1.975 AU, e 0.176, i 9.9 deg, rms 0.035"). It previously failed the third-exposure check (nothing at the predicted spot 35 min later).
- False-link control: plan 4 shifted 6' in 8 directions -> 0 links in all 8. Chance links at this density are rare (< ~1 in 8 runs), which conflicts with the failed third-exposure check; open.
- No other unknown links: most Oct 7 unknowns move out of the plan 4 footprint in 5 days.
- Link 1 wider third-exposure search (r0105404005001001018_0001_wfi08_f106, 35.2 min after the plan 4 pair; out/link1_third_wide.png): along-track 1-sigma 1.5". Template-subtracted, nothing at the expected S/N ~8 within +-8". Only source near the prediction (1.23" along, 0.35" cross) is a flagged hot pixel (DQ DO_NOT_USE + OTHER_BAD_PIXEL, IPC-coupled neighbors flagged) accumulating charge in all three read intervals (not a cosmic ray). The object could only hide on that pixel (~0.8 sigma along-track). Verdict: link very likely false; not reportable.

## Plan 3 F062 streak survey (2026-12-10, analysis/17_streak_survey.py)

- 1,512 detector images (1,432 with same-sky references; mean searched fraction 0.60), 3.7 h on the small server. Each image differenced against the two nearest other exposures of the same sky (reprojected), lines >= 15" via Hough.
- 7,674 raw lines. Filters: not pointing at a bright/saturated star (star_ext <= 3), fill >= 0.4, median S/N >= 8 -> 5,393; drop diffraction-spike angles (PA 12, 49.5, 73.5, 107.5, 133.5, 168 +-4 deg; fixed roll in plan 3) -> 2,234; drop features recurring at the same detector position in >1 exposure (e.g. a bright fixed artifact on wfi05) -> 2,047; isolated (<= 2 lines within 200 px) with two references -> 241 streaks in 153 images, 66 exposures (roman_gc/streak_survey_plan3_F062_final.csv). Median length 17", longest 91".
- The spike-angle cut also removes real streaks along those angles: both hand-studied 011_0003 streaks (PA 130 and 76) are cut; the video adds them back by hand.
- Not yet: ramp timing per streak, linking streaks across consecutive exposures (a fast mover would reappear shifted).

## Light curves, microlensing, variables, distant movers (2026-12-11)

Method (analysis/19_lightcurves.py, 20_microlensing.py): L4 PSF catalogs (in s3://stpubdata/roman/public/1054/**L4**/, not L2). For every plan 5 detector catalog, each star is matched (0.1") to every plan 3 exposure of the same filter; change = plan 5 minus plan 3, using the **total catalog flux within 0.5"** (the pipeline splits blended light differently in each exposure: single-source differences gave ~3% fake changes of up to 4 mag). A star must be matched in both dates (about 6% of faint F213 stars appear in one catalog and not the other, in both directions: confusion incompleteness). Each difference is corrected by the median of the 80 nearest well-measured stars of similar magnitude; z = change / robust scatter at that magnitude. Run: 1,512 anchors, 45 min on the small server; ~27M F062, 21M F184, 21M F213 star rows (overlaps counted twice). Per-anchor outputs in roman_gc/lc_out (persistent); summary in roman_gc/lc/.
- First full run crashed the server in combine() (all 27M F062 rows in memory); combine now streams per anchor. tools/nexus_restart.py restarts the server (spawn-page xsrf token) and opens a kernel.

Known events: OGLE EWS 2026 (929) + KMTNet 2026 (1,319) alert tables; 395 inside the footprint box, 95 active (A > 1.05) at a Roman epoch, 33 of those measurable in the catalogs. Recovered clearly: KMT-2026-BLG-2105 (predicted +0.61 fade, measured +0.16/+0.18/+0.17 in F062/F184/F213, z 8-11; ground blending) and KMT-2026-BLG-1867 (+0.18 predicted, +0.54/+0.20/+0.20, z 14-22). Weak or missed: 1750, 2108, 2151 (faint sources).

Microlensing-like (achromatic) selection: |z| >= 5 in >= 2 filters, same sign, filters agree, steady within the night: 17,643 (mostly F184+F213 only: red giant variability). Tight (all 3 filters, chi2 < 6 with 3% allowance, zs < 2, |change| >= 0.1): 421 (181 brightening); >= 0.2 mag: 47. None within 1" of a known 2026 event. Oct 12 check (plan 4 F106/F129/F158 vs a local color relation from neighbors): scatter 0.05 (F158) to 0.2 mag (F106), coarse. Gold (|change| >= 0.2, Oct 12 between 0 and the Oct 19 change, same sign, > 2 sigma): 14. Image check (F213 difference cutouts, out/lc/ml_gold_cutouts.png): #2 (l=0.21 b=+0.95, F213 15.2, -0.78 mag) and #3 (l=-0.59 b=-1.63, F213 17.4, -0.63 mag) are clean isolated brightenings; #5 (-0.28) weaker but real; #1 (-0.86, F213 13.0) has a saturated core on Oct 19, suspect; #14 (+1.12 fade) shows only a dipole, probably not real. Tables: out/lc/ml_gold.csv, ml_candidates.csv. CDS (VizieR, SIMBAD) unreachable 2026-12-11 from the Nexus and locally: known-variable check not done.

Variable census: 38,990 stars change significantly (|z| >= 5, both measures agree) in >= 2 filters between Oct 7 and Oct 19 (0.2% of stars; peaks at F213 16-18, 0.3%). Median |change| 0.12 mag (F213); F184/F213 change ratio median 1.02. 3,028 change by >= 1 mag (not vetted; expect artifacts). Only two epochs per filter: no periods or classes. Table: roman_gc/lc/variables_2filt.parquet.

Distant slow movers (idea 3): not feasible. F062 solid sources (>= 2 dithers) with no Oct 19 counterpart: 0.1-0.2% at mag < 20, 0.6-0.9% at 20-22, 3-5% at 22-23 (confusion incompleteness) => ~1e5 false single-night detections per night at the depth where Kuiper Belt objects would be. Known distant objects in the field (SkyBoT): 2 KBOs (V 25.4, 25.9), a 5:4 resonant (V 29.8), one Centaur, comet P/2019 A6 at 8.4 AU: all below the 60 s catalog depth (~22-23). Expected new KBOs brighter than 22 in 7 deg2 at ecliptic latitude -5.7: ~0.1.

## Paschen-alpha excess search (2026-12-11): negative

Method (analysis/21_paa.py): per plan 5 F184 detector, total light within 0.5" in F184 (plans 3+5), F213 (plans 3+5), F158 (plan 4), star matched (0.1") in every catalog; excess e = (F184-F213) minus a robust quadratic in (F158-F213), plus e3/e5 per date and es from each star's own catalog magnitude. Validation list: Dong et al. 2011 (arXiv:1105.1703) tables 3-4 parsed from the arXiv source (152 primary, 189 secondary; out/lc/dong2011_paa.csv). Their positions are offset from Roman by (-0.11", -0.34") (RA, Dec); corrected in the CSV (originals kept).
- Recovery: only 36 primaries measurable (most are K 9-11 and saturate in Roman 60 s exposures; no catalog stars brighter than about AB 13 in F213). Strong emitters (narrow-band ratio r >= 2) show median e = -0.09 mag, 2 of 7 at z <= -3 on both dates (WC9 #94: -0.14, WC8-9 #28: -0.11). F184 is ~15x wider than the HST narrow band: EW dilution leaves typical emitters at 0.01-0.1 mag.
- False positives dominate: (1) halos of bright saturated stars (catalog flux within 0.5" differs by filter; Roman catalogs drop or mis-measure the brightest stars, so a catalog-based veto misses them; a 2MASS K < 10.5 veto from IRSA, radius 2"-30" by K, removes most); (2) saturation onset in F158 and F213 at AB 15-16 (candidate rate 7-8x higher there); (3) the quadratic color fit fails at F158-F213 > 4 near Sgr A* (replaced by a local same-color comparison, 5' radius).
- After all vetoes: 2,779 at z <= -5. Symmetry test on faint stars (F158 16.5-20): F184 *deficits* at the same significance occur at 41 per 1e4 stars vs excesses at 19 per 1e4. No excess population above the systematic tails. Conclusion: a catalog-level Pa-alpha search with 60 s Roman commissioning data is not viable; it would need image-level photometry of saturated stars or longer/narrower data.

## Microlensing candidates 2, 3, 5: image-level vetting (2026-12-11, analysis/22_ml_vet.py)

Method: forced aperture photometry (r 2 px, sky 6-10 px) on every cal image covering each target (plans 3-5: 12-18 exposures), calibrated against 150 nearby comparison stars of similar F213 brightness (one set, measured identically). Plans 3/5: change vs plan 3 in the same filter. Plan 4 (other filters): residual from a fit of each comparison's plan 4 magnitude on its plan 3 F062/F184/F213 magnitudes. Results: lc/ml_vet_phot.csv (Nexus), out/lc/ml_vet_lightcurves.png.
- Controls: KMT-2026-BLG-1867 (target recentered 0.35" onto the Roman star) measured +0.09 (plan 4) and +0.22 (plan 5), KMTNet model predicts +0.07 and +0.18, achromatic. KMT-2105 plan 5 +0.16 to +0.19 (catalog gave +0.16 to +0.18); its plan 3/4 points are noisier (plan 3 F184/F213 -0.06, plan 4 ~0 vs ~+0.07 expected with blending).
- Candidate 2 (RA 265.60401, Dec -28.25924): plan 3 flat within 0.015 over 5 h; plan 4 -0.27/-0.22/-0.17 (F106/F129/F158, +-0.03; slight trend with filter, possibly color-fit systematics); plan 5 -0.781/-0.769/-0.786 (F213/F062/F184, +-0.03). Flux x1.0, x1.22, x2.05: accelerating rise. Core flagged saturated in plan 5 F213 (flux still consistent).
- Candidate 3 (267.65977, -30.27733): plan 3 flat within 0.04; plan 4 -0.32/-0.34/-0.34; plan 5 -0.590/-0.574/-0.575. Flux x1.0, x1.36, x1.71: decelerating, near peak at plan 5.
- Candidate 5 (268.68558, -29.54384): plan 3 flat; plan 4 -0.11 (all filters); plan 5 -0.24/-0.26/-0.26.
- All changes are achromatic from 0.6 to 2.1 um to within 0.02-0.03 mag in plans 3/5; plan 5 filters were taken ~2.5 h apart on different detector positions, ruling out persistence, one-off artifacts and asteroids. A pulsating red giant would change much more in F062 than in F213.
- Single-lens fits (grid over t0, tE, u0, blend fraction, free baseline): chi2 8.1/11.1/7.8 for 12/13/15 points (constant model: 2086/1628/323). Peak MJD allowed: cand2 61330-61345 (Oct 17 to Nov 1), cand3 61330-61332 (Oct 17-19), cand5 61330-61364. tE unconstrained. Caveat: the same fit puts KMT-2105's peak at 61323 (true 61308.8), so three epochs constrain peak dates only loosely.
- Earlier variability: Gaia DR3 (2014-2017, ESA archive) has cand2 at G 20.03, BP-RP 3.5, 267 G observations; its scatter (sqrt(N)/flux-SNR = 0.095) is at the 54th percentile of 1,831 similar stars within 3'. cand3/cand5 are not in Gaia. VVV VIRAC2 (ESO TAP safcat.VVVX_VIRAC_V2_SOURCES, Ks 2010-2019, 180-220 epochs): cand2 Ks 14.09, MAD 0.018 (15th percentile of 731 similar stars); cand3 Ks 16.56, MAD 0.095 (26th pct); cand5 nearest VIRAC2 source 0.56" away (Ks 16.20, 39th pct; match uncertain). All quiet before 2020. cand2's VVV Ks matches its plan 3 (unbrightened) F213 level, so plan 3 is the baseline.
- Not in the 2026 OGLE EWS / KMTNet alert lists checked earlier (none within 1"). Peaks fell near the end of the bulge season; KMTNet's post-season EventFinder may still catch them.
- ESO TAP needs POINT('ICRS', ra, de) and CIRCLE('ICRS', ...); Gaia TAP accepts POINT(ra, dec).

## Candidate 3 on a fourth date from dataset J (2026-12-11, analysis/23_ml_jdates.py)

- Dataset J (program 1054 plans 1-2, IM_66_6_V2, F087/F146/F213) exposure tables queried per detector and saved as obs_1054_plan{1,2}_all.csv on the Nexus. Plan 1 (Sep 15-16) covers none of the candidates or controls; plan 2 (Sep 29-30) covers only candidate 3: 45 exposures over 7.3 h (F146 35, F087 5, F213 5).
- Same 150-star comparison set as 22_ml_vet. Result vs Oct 7: F213 (same filter) +0.287 (n 5, sd 0.005), F146 +0.271 (color prediction, n 35, sd 0.018), F087 +0.252 (n 5). Steady within 7 h; achromatic within 0.03 from 0.87 to 2.1 um.
- Candidate 3 relative flux: Sep 30 0.78, Oct 7 1.00, Oct 12 1.36, Oct 20 1.70. The rise speeds up, then slows: the shape of a microlensing peak. Single-lens fit on per-date, per-filter means: chi2 2.5 for 12 points, peak about MJD 61330 (Oct 17), tE 11-286 d (unconstrained), best u0 0.065, blend fraction 0.2. The same method misplaced KMT-2105's peak, so take the date loosely.
- Caveat: J plan 2 was taken before the first focus adjustment with the 0.1 Hz oscillation. The comparison stars share the PSF, so aperture losses calibrate out unless the target's blend differs.
- tools/nexus_restart.py now recreates the /home/jovyan/work/roman_gc symlink after a restart.

## Orion JuMBO test with dataset C (2026-12-11): not viable

- JuMBO list: Pearson & McCaughrean 2023 (arXiv:2310.01231) table, 42 pair centers (out/orion/jumbos_pm2023.csv). Dataset C = program 1083 plan 3 (F062/F106/F146/F158/F213, 294 s); plan 1 is dataset K. All 42 covered, 3 exposures per filter.
- Roman L4 catalogs within 0.6" of each pair center: 19 of 42 have no source in any filter; most others show one unresolved source in F146-F213; only JuMBO 18, 26, 40 split into two (F158/F213). Separations are 0.07-1.0"; the C images were taken before final focus, in bright nebulosity.
- JWST NIRCam already resolves all pairs at 3-4x Roman's resolution and greater depth, so Roman adds nothing except a 4-year second epoch, and the published table gives only pair centers. Literature: Luhman 2024 argues the sources are reddened background stars; VLA proper-motion limits for JuMBO 24 (arXiv:2504.15519). Dropped.

## Dataset K shift-and-stack search for slow movers (2026-12-11, analysis/24_k_shiftstack.py)

- K = program 1083 plan 1: one field on the ecliptic (RA 302.7-303.6, Dec -20.2 to -19.6; ecliptic lat 0.1, galactic b -26), no dithering, 294 s exposures: F146 Sep 30 16:20-18:19 (24), F106 20:13-00:16 (48), F158 Oct 1 02:04-06:07 (48). SkyBoT: 115 known objects within 0.45 deg, all asteroids (no known TNO, Centaur or Trojan).
- Expected rates here (circular orbits, Earth/L2 motion): 5 AU 1.07"/h east; 10-30 AU 1.1-1.3"/h west; 45 AU 0.82"/h west; 100 AU 0.44"/h west.
- Method: bin 2x2 (0.22"), WCS integer registration (pointing drift up to 14 binned px over 4 h), per-pixel median subtraction, mask saturated/bright-star pixels, clip |z| > 6 per frame, shift-and-stack over 842 integer total displacements (0.25-2.2"/h, within 15 deg of the ecliptic both ways), local maxima >= 6.5 sigma. Confirmation: stack F158 and F146 frames along the sky track extrapolated from the F106 detection.
- Pilot WFI10 (F106): fakes recovered 97-100% at AB 25.5-27.0, 44% at 27.5, ~0 at 28 (single-pixel injection, conservative). 83 peaks >= 6.5; the slow eastward ones (0.27-0.34"/h, not a physical orbit) show nothing in F158/F146 (artifacts). Confirmed in both other filters at the extrapolated position: #0 (bin 1328,604) S/N 19.9 / F158 15.9 / F146 9.5; #1 (1522,1228) 17.8 / 15.7 / 9.3; #2 (72,1115) 12.0 / 11.1 / 10.6; #5 (44,632) 8.3 / 6.3 / 9.9. All move 0.78-0.85"/h west along the ecliptic: Kuiper belt at ~45 AU (cold classical-like). Full 18-detector run started (kstack/run.log).
- Full run (clip 6): 564 peaks over 18 detectors (0.281 deg^2); 63 seen again in F158 and F146 at the extrapolated track (F158 max within +-4 binned px >= 5 sigma and F146 >= 4, or F158 >= 7). 62 move west at 0.57-1.01"/h (circular-orbit distances: 4 at 20-35 AU, 19 at 35-42, 26 at 42-48, 10 at 48-60, 3 at 60-100), one moves east at 1.62"/h (WFI02, RA 303.2058 Dec -19.8812; no known object: nearest SkyBoT asteroids move 7-30"/h; possibly a Hilda-zone object). Estimated F106 AB 26.7-28.1 (from stack S/N, about +-0.3 mag). List: out/orion/k_kbo_candidates.csv, kstack/k_candidates_seen.csv.
- Surface density ~220 per deg^2 to F106 ~27.9 (R ~28.4 for typical KBO colors). Published: Bernstein et al. 2004 (astro-ph/0308467) differential 100 x 10^0.6(R-26.5) per mag per deg^2 for R <= 26.5 with a break near R 25-27 (Fuentes et al. 2009, arXiv:0810.2296, ecliptic roll-over near R ~27). Consistent for a field at ecliptic latitude 0.1.
- Blind spot: the per-frame clip at 6 sigma removes movers whose single-frame peak exceeds 6 sigma (F106 brighter than ~26.5), which is why none brighter than 26.7 were found. Rerunning all detectors with clip 30 (kstack_c30/); cosmic-ray false peaks are rejected by the F158/F146 check.
- Clip-30 rerun (2026-12-12): 23,697 peaks (cosmic-ray residue; WFI10 alone 11,095), 98 pass the F158/F146 check. All 63 clip-6 objects recovered (stack S/N ratio 1.00). 5 new bright objects, each with F146 S/N 45-82: F106 AB 24.9-25.5, all west at 0.80-0.85"/h (~43-46 AU). The other 30 new passes are faint (AB 26.4-28.1), mostly at 0.27-0.34"/h (bottom of the rate grid), concentrated on WFI01/10/13 (the detectors with the most residue), and only weakly seen in F146 (mostly S/N < 4): treated as artifacts. Final list: 68 candidates (K01-K05 are the bright ones; ids renumbered by F106 magnitude), out/orion/k_kbo_candidates.csv. Magnitudes of the new ones are scaled from the clip-6 calibration via stack S/N.

## Dataset K: rotation of known asteroids (2026-12-12, analysis/26_k_rotation.py)

- Input: the 3,698 MPC-selected positions of 50 known asteroids (out/mpc_obs_selected_K.csv), 294 s cadence over F146 (2 h), F106 (4 h), F158 (4 h). 45 objects with >= 30 points searched: per-filter offsets + 2-harmonic Fourier series, periods 0.3-16 h; significance from 100 within-filter shuffles.
- Common mode across objects per exposure: rms 0.033 mag (frame zero points are stable). Most objects have reduced chi2 2-4 against constant brightness (errors from catalog S/N underestimate the scatter; the shuffle test absorbs this).
- Significant variability (dchi2 well above the shuffle 99th percentile):
  - 689346 (2013 FW33), H 17.3: amplitude 0.6 mag; P 4.94 h, or ~11 h (equal chi2).
  - 66213 (1999 CQ33), H 15.6: amplitude 0.5 mag; P 3.56 h preferred, 7-10 h not excluded.
  - 220677 (2004 RY218), H 15.1: amplitude 0.3 mag; P 2.92 h or 5.8 h (single vs double peak).
  - 58170 (1990 SB5): marginal (2.82 h), not claimed.
- Periods are ambiguous because the 3 filter blocks have free offsets and gaps; amplitudes are firm. None of the 4 has a period in JPL SBDB (checked 2026-12-12; LCDB not checked). Not enough for a Minor Planet Bulletin period claim; usable as amplitude/period constraints. Plot: out/k_rotation.png.
- Solar AB colors in Roman filters (CALSPEC sun_reference_stis_002 x SVO Roman/WFI curves): F106 -27.045, F146 -26.936, F158 -26.904; F106-F158 = -0.14, F106-F146 = -0.11.

## Dataset K: Kuiper belt candidates, photometry, colors, binarity (2026-12-12, analysis/27_k_colors.py)

- Native-resolution (0.11") shift-and-stack per candidate and filter: 121 px sky-fixed boxes aligned by WCS (cubic subpixel), per-pixel median subtracted, motion refined on a 2-stage grid (0.125 px/h), aperture r 3 px, calibrated with 80 isolated catalog stars per detector and filter (catalog psf_flux nJy). Control: a fake mover with the same flux, off the rate grid, 25 px away. Fake recovery median 0.98 (F106), 0.99 (F158), 0.96 (F146); 10-90% 0.81-1.12.
- Magnitudes revised: the search's stack-S/N magnitudes were too faint for bright objects, by up to 3.5 mag, because the per-frame clip (6 or 30 sigma) removed their cores. Aperture photometry: 9 candidates brighter than F106 25 (12 brighter than 25.5), brightest K05 at F106 23.37 (H_V ~7.4 at 46 AU, ~150-250 km). Columns F106_phot/F158_phot/F146_phot added to out/orion/k_kbo_candidates.csv; F106_ab renamed F106_ab_stackest. The surface density note above used the old magnitudes.
- Colors (38 with S/N > 10 in F106 and F158): F106-F158 relative to the Sun weighted mean -0.12, spread 0.15 (reduced chi2 80 about the mean). Caveats: the filters were observed in sequence hours apart, so rotation (0.1-0.5 mag in the bright ones, below) enters the colors; absolute colors depend on the commissioning catalog flux calibration. Not yet a usable taxonomy result.
- Variability of the 13 with F106 S/N > 40 (per-frame aperture fluxes, 4-bin ranges): K04 (0.23 / 0.49 mag in F106 / F158), K05 (0.12 / 0.30), K31 (0.37 / 0.53), K40 (0.16 / 0.24), K01 (0.25 / 0.22) vary; others flat within ~0.1.
- Binarity: one- vs two-PSF fits on stacks with S/N > 15. At S/N > 100 the empirical PSF mismatch dominates (the fakes also prefer two components, separation ~0.07"). Two-component improvements larger than the fake's occur in single filters only (K05 F158, K03/K31/K39 F146, K32 F106), never consistently across filters: no binary detected. The test is insensitive to companions closer than ~0.15".

## Dataset K: MPC check of the Kuiper belt candidates and unidentified-object report (2026-12-12)

- MPChecker for all 68 candidates (geocentric, 10' radius, V < 30): 131 known objects nearby, all main-belt except TNO 2020 KO54 (a 39, e 0.30, 15 Subaru obs over 28 days in 2020; V 26.3 predicted; JPL 3-sigma along-track uncertainty ~21 deg). The field is near the stationary point (elongation ~65-70 deg), so known main-belt asteroids move only 2-36"/h here; none moves below 2"/h, and none sits on a candidate. SkyBoT had missed 2020 KO54.
- Link test (analysis/28_ko54_link.py: barycentric two-body fit of the 2020 data plus each candidate's F106 track ends): K08 fits (chi2 19.7 for 34 values vs 9.3 for the 2020 data alone; a 39.7, e 0.27) but so do K66, K46, K54 (fainter, 27.3-27.8). K08 is F106 26.4 vs expected ~25.1-25.8. Prior probability that 2020 KO54 lies in the field ~5%. Inconclusive.
- Stack astrometry (27_k_colors.py centroid step) for the 13 brightest: one position per filter; the three lie on a line within 0.01-0.15" for every object (independent confirmation of real linear motion). Report mpc/roman_1083_unidentified.psv/.xml (37 positions; K02 F158 and K08 F146 dropped: masked pixels in the aperture). Not submitted.

## MPC: SARC verification (2026-12-13)

- The SARC page (docs.minorplanetcenter.net, data-and-services/sarc) does not list code 289; Hubble (250) and JWST (274) go to the SARC Chair. For unlisted archives, the October 2025 MPC newsletter asks for a Jira ticket plus an email to sarc_committee@googlegroups.com. A program code does not cover singletons; they must be requested in the SARC application.
- Singletons in roman_known_asteroids.psv (no other detection of the same object within 6 h): 410 positions of 394 objects, all but one in program 1054.
- SARC email sent by Rob (by 2026-12-14). Jira ticket MPCHLP-7399, opened 2026-12-10; no reply as of 2026-12-13.

## Microlensing candidates 2, 3, 5: follow-up checks (2026-12-13, analysis/29_ml_followup.py)

- 2026 event lists re-fetched: OGLE EWS ~950 events (unchanged), KMTNet 2,248 (was 1,319). The nearest event is 4-16' from each candidate: still not alerted.
- SIMBAD (simbad.harvard.edu TAP) and VizieR (vizier.cfa.harvard.edu: VSX, Gaia DR3 varisum, 2MASS): nothing within 2-5". CDS Strasbourg still returns 404; use the mirrors.
- MAST: no Roman data after Oct 20 at any candidate. The plan 1 (Sep 15-16) L3 sky-cell mosaics listed near candidate 3 (skycell 267m31x37y58, wfi04) have zero weight at its position, as the Dec 11 check found.
- KMTNet policy: 2026 data are proprietary to 2027-07-01; no data for events KMTNet did not find itself unless agreed; light curves only for co-authorship. OGLE contact: udalski@astrouw.edu.pl (from a 2004 paper, unverified).
- Follow-up plan and OGLE email draft: ml_followup.md.
- Local .venv now has astroquery 0.4.12 and roman_datamodels 1.2.0.

## Gaia DR4 lens-resolution test (2026-12-13)

Not feasible with L3 coadds: FWHM about 0.17", 26 events measured, no shape or color-offset excess, injections at 40-60 mas detected at 15-25% (false-positive rate about 10%). Details in ml_followup.md.

## Non-image products and metadata (2026-12-13)

- **Guide windows (`*_gw.asdf`, about 1 MB, MAST only, not on S3):** 16x16 px patch read about every 0.19 s (5 Hz), about 600 frames per 156 s exposure, signal and pedestal resultants with UTC times. Sep 15 (plan 1): pseudo guide star, no star in the window, a few cosmic-ray hits. Oct 7 (plan 3): a real guide star, about 26,000 DN per frame, 3.7% frame-to-frame scatter (includes pointing jitter). Also an `*_face.asdf` (average guide-star image, 7 KB). Uses: 5 Hz light curves of bright stars (flares, eclipses, occultations of guide stars by asteroids), pointing jitter, cosmic-ray hit rate at high time resolution.
- **Dark and flat calibration exposures are public:** programs 1010, 1011, 1039 (WFI_IM_DARK, WFI_SP_DARK, WFI_FLAT; L1 ramps, from Sep 30). Darks are the clean way to count cosmic rays and new hot pixels over time.
- **L2 files were reprocessed:** file_date 2026-12-04, S3 last-modified 2026-12-09, romancal 1.2.0. JUMP_DET (dq value 4) is now set, but only in 6-resultant exposures (IM_66_6, plans 1-2), where it covers 95% of pixels (unusable). Oct 7 IM_60_5 exposures: 0%. GW_AFFECTED_DATA (16) marks 0.78% of pixels (the guide window rows). Earlier analysis read the files before Dec 9; photometry may differ slightly from the current files.
- **Cosmic-ray rate as a space-weather monitor** is already done for JWST (arXiv:2602.02134, see the 2026-12-08 brainstorm). Not pursued.
- Read only part of a file: `fsspec.open(url, block_size=2**22)` plus `asdf.open(lazy_load=True)` reads the dq array of a 300 MB cal file in 4 s.

## Large variables (>= 1 mag): vetting (2026-12-13, analysis/32_bigvar_vet.py)

- Of 3,028 stars changing >= 1 mag: 2,416 are faint F062 "fades" with inconsistent single-source and total-light changes (cons 2%): a faint-end artifact. 189 change >= 1 mag with the same sign in both F184 and F213 (out/bigvar/bigvar_ir.parquet; most are F213 > 21, untested).
- Image-level forced photometry (22_ml_vet.py method) on the 32 with F213 < 20: 25 fail (no change in the images; mostly high within-plan-3 scatter zs, crowded center near Sgr A*, or saturated). 7 confirmed, all FADING Oct 7 to Oct 19, F184 and F213 nearly equal changes:
  - v32259 (266.9611, -27.7855) +1.19/+1.28; v765 (268.2751, -29.8033) +0.98/+0.93, F062 +1.09, Oct 12 +0.5 (steady achromatic decline); v16686 (265.7622, -28.6055) +1.56/+1.57; v6142 (267.3931, -27.6911) +1.27/+1.09; v5324 (265.4054, -28.8297) +1.04/+1.03, Oct 12 +0.3; v27917 (265.8647, -29.6610) +1.22/+1.03; v28647 (266.2827, -30.3007) +1.59/+1.59 (very faint in stamps, weakest).
  - v38714 rejected (blend dipole in difference image).
  - Oct 12 (plan 4) values for v16686, v6142, v27917 show a strong F106 < F129 < F158 trend (color-prediction method, likely unreliable for very red stars).
- None is in the 2026 OGLE or KMTNet lists (nearest event 187" to 3,233"), VSX or Gaia DR3 variability. Each has a VVV counterpart within 2".
- Stamps: out/bigvar/stamps_faders.png. Per-exposure photometry: out/bigvar/bigvar_vet_phot.csv; summary out/bigvar/summary.csv.
- Interpretation open: declining tails of unalerted microlensing events (magnified on Oct 7), or slow eclipses or dimming events. Next: check the Sep 15-30 (plans 1-2, F213 in common) exposures and the VVV VIRAC2 light curves (2010-2019).

## Guide-window light curves (2026-12-13, analysis/33_guide_windows.py)

- Downloaded all guide-window files for programs 1054 and 1083 from MAST: one per visit per detector, 7,684 of 7,686 (2 failed), 7.7 GB in out/gw/raw. Each is a 16x16 px patch read every 0.19 s.
- 6,733 windows track a real star (4,154 distinct guide stars); 950 are pseudo guide stars with no star (mostly Sep 15-16). About 9.9 million frames, about 380 star-hours.
- Precision: median 1.3% per 0.19 s frame; 0.07-0.4% in 1-minute bins. Pointing jitter about 0.1 px rms.
- Event search (runs of >= 2 frames beyond 5 sigma after decorrelating against centroid and background): 6 events, all artifacts (cosmic rays next to the star, slow drifts). No dips (occultations) or flares.
- Cross-date: 191 star-filter pairs on the same detector on two dates agree to 0.001 mag median; largest changes 0.1-0.17 mag, with large within-date scatter (unreliable).
- Long windows: 51 in program 1083 (2-4 h each; 26 stars, some in three filters over 14 h) and 17 short ones in 1054. One variable: SC53000604 = Gaia DR3 6866467986823512832 (G 12.74), a known eclipsing binary (VSX type E, P = 0.606 d), with a 2.7% smooth change over 4 h. The method recovers it; the other 25 are flat to about 0.1%.
- Verdict: high-quality data, but nothing new. Parked. Products: out/gw/summary.csv, lc.parquet, events.csv, window_stats.csv, cross_date_samedet.csv, k_guide_lcs.png.

## Seven faders vs VVV VIRAC2 history (2026-12-13)

No Roman data before Oct 7 for any of the 7 (plans 1-2 cover none; nearest detector center 6'-68' away). VIRAC2 (ESO TAP safcat.VVVX_VIRAC_V2_SOURCES and _REJECTED_SOURCES, Ks 2010-2019; Ks Vega + 1.85 = AB, checked on cand2). Roman F213 AB Oct 7 / Oct 19 vs VVV:
- **v6142** (267.3931, -27.6911): VVV Ks AB 14.94-15.10 (2nd-98th pct), MAD 0.024, 216 epochs, 0.26" match. Oct 7 15.35 (near baseline), Oct 19 16.45: 1.35 mag below anything in 9 years. A steady star in a deep dimming event.
- **v765** (268.2751, -29.8033): VVV 17.41-17.80, MAD 0.055, 190 epochs, 0.65". Oct 7 17.57 (baseline), Oct 12 +0.5, Oct 19 18.50: steady decline 0.7 mag below the VVV range, achromatic F062 to F213.
- **v5324** (265.4054, -28.8297): only a rejected VIRAC2 source at 0.33", Ks AB 19.0 (6 detections). Oct 7 16.99 (2 mag brighter than VVV), Oct 19 18.02. An outburst or microlensing event in decline.
- v16686: VVV source at 0.29" is a large-amplitude variable (MAD 0.22, range 1.4 mag) but 2 mag fainter than Roman; a bright neighbor at 1.1". Blend; unclear.
- v27917: known strong VVV variable (MAD 0.245, Stetson I 8.6); Oct 7 at its median, Oct 19 0.35 below its range. Ordinary large-amplitude variable.
- v32259, v28647: only faint rejected sources at 0.3-0.6"; Roman brighter on Oct 7 and fainter on Oct 19 than VVV by similar amounts. Unclear.
Products: out/bigvar/virac_faders.csv.

## Large variables: the 157 fainter ones (2026-12-13, 32_bigvar_vet.py faint)

Image-level photometry on the 157 with Oct 19 F213 >= 20: 156 show no change in the images (median image change 0.00 mag): catalog artifacts. One real: **v4139** (267.5830, -28.9180), F213 AB 18.99 (Oct 7) to 20.21 (Oct 19), F184 +1.50, F213 +1.22. VVV: rejected source at 0.07", Ks AB 18.45-19.23 (MAD 0.15, 25 detections); Oct 7 at its median, Oct 19 about 1 mag below its range. Not in VSX or Gaia variability. A third dimming star, weaker case (faint, noisy VVV history). Totals for the 3,028 large variables: 8 real, all fading; the best are v6142, v765 (steady for 9 years, then dimming) and v5324 (2 mag above its VVV level, then fading). Table: out/bigvar/summary_all.csv.

## 3D red clump map of the bulge (2026-12-13, 34_bulge3d.py, 35_bulge3d_data.py, viz/bulge3d/): ABANDONED

Rob dropped it: the 3D render did not work. Per-tile scatter (about +/-0.3 kpc, detector zero points) is as large as the field is wide, so no clean 3D shape at true scale. All code, data and the page were deleted 2026-12-13; the numbers below are the only record.

- Input: plan 5 (Oct 19-20) per-anchor tables in roman_gc/lc_out (F184, F213), merged on the Nexus: 18,679,201 stars with both filters (6 and 10 duplicate pairs only: anchors do not overlap). Output in roman_gc/b3d/ and out/b3d/.
- Red clump: diagonal band in F213 vs F184-F213, from (-0.2, 15.4) to (0.9, about 18.4). Redder clump stars are fainter than F213 18.5 and incomplete, so colors above 0.9 are cut.
- Extinction ratio A_F213 / E(F184-F213) = 2.75 (minimum clump width 0.252 mag over 2.0-3.4). Dereddened K0 = F213 - 2.75 (F184-F213); whole-field clump peak K0 = 15.717, sigma 0.254, about 2.0 million clump stars; 3.6 million candidates within 0.6 mag.
- Distances: zero point set so the field mean is R0 = 8.2 kpc (not measured). 2,141 4' tiles, statistical error 0.015 mag (60 pc) each, but tile-to-tile scatter 0.08 mag in stripes that follow the detector layout (likely per-detector zero points).
- Tilt: dmu/dl = -0.033 +/- 0.009 mag/deg (east side nearer) -> structure at 49 deg to the line of sight (42-58 deg across latitude strips), steeper than the 27 deg main bar; agrees in sense with Nishiyama et al. 2005 (distinct inner structure at |l| < 4 deg). Also +0.025 mag/deg in latitude (farther above the plane), unexplained.
- Dust: clump color map shows the central molecular zone lane along b = 0 (F184-F213 up to 0.7, vs -0.2 at b = -2).
- Page: viz/bulge3d/index.html plus stars.json (220k candidates), tiles.json, cmd.json, fit.json. Serve locally: python3 -m http.server in that folder. Publishing as an artifact was blocked by the auto-mode check.
- Possible next steps: per-detector zero-point correction (would remove the stripes and tighten the tilt); compare plan 3 for a second independent pass.

## Dust-depth 3D starfield (2026-12-13, 36_color_depth.py, viz/color_depth/)

- 450,000 random plan 5 stars with F184 and F213 (e < 0.05; 18.6 million matched). Sky position across, depth from F184-F213 (reddening; blue front, red back), point size from F213. Slider mixes in faintness as depth. A visualization only: depth is dust ordering, not distance.
- Serve: python3 -m http.server in viz/color_depth. Nexus copy: roman_gc/cdepth/.
- Detector gaps (about a third of the sky area incl. the ragged edge) filled from plan 3 (Oct 7) by 37_fill_gaps.py: 8" cells with <= 2 plan 5 stars, plan 3 stars de-duplicated at 0.25", same sampling rate. 212k fill stars added (662k total); fill density 14.1 vs 12.4 stars per cell (14% high).

## Dust terrain (2026-12-13, 38_dust_terrain.py, viz/dust_terrain/)

- Height = median F184-F213 of stars with 14.5 < F213 < 18.5 in 1.5' cells (662k-star sample incl. plan 3 gap fill), Gaussian-smoothed 1 cell, minus the clearest cell (-0.204). Range 0 to 1.03 mag reddening = up to 2.8 mag extra F213 dimming (x 2.75). Plan 5 field only; sparse edge cells dropped.
- Surface draped with the stars in real colors, or dust shading. Labels: Sgr A*, Sgr B2, the Brick, Sgr C. Densest clouds read low (background stars hidden).
- Serve: python3 -m http.server in viz/dust_terrain.

## Cloud depth from star counts (2026-12-13)

- Method: in a dark cloud, stars in front survive and stars behind vanish. The floor of the bright-star count (F213 < 17.5, plan 5) inside a cloud, relative to nearby clear sky, gives the share of stars in front of it. Dark cells are picked with half the stars and measured with the other half (no noise bias). Detector gaps masked.
- Code: analysis/39_cloud_depth_extract.py (5.72M F213 stars in |l| < 1.1, 5.17M with F184), 40_cloud_depth.py (first pass, threshold-biased, superseded), 41_cloud_floor.py. Nexus: roman_gc/cmz/.
- Transmission in the darkest 5% of cells within 3' (F213 < 17.5; survivor median color vs clear sky):
  - Sgr C 0.25 (redder survivors, 0.83 vs 0.58); 20 km/s 0.20 (redder, 0.86 vs 0.59); 50 km/s 0.42; Brick 0.30 (bluer, 0.32 vs 0.47); dust ridge c/d 0.39-0.47 (bluer); e/f 0.31; Sgr B1 0.29; Sgr B2 0.30 (redder). Three Little Pigs: no dark core (0.79).
- Reading: a cloud at the center would let about half the stars through, or more. Every bias here pushes the measured value up (partial opacity leaks reddened stars from behind; smoothing dilutes cores; the magnitude cut favors nearer stars). So values well under 0.5 mean the cloud is on the near side.
- Result: Brick, Sgr B2, Sgr B1, Sgr C, 20 km/s and dust ridge e/f on the near side; 50 km/s and dust ridge c/d nearer the center. Agrees with the literature for the Brick (Nogueras-Lara 2021) and most clouds; Sgr B2 is contested in the literature (far-infrared work puts it behind).
- Limits: "within 3'" can pick a neighboring dark patch, not the named cloud; the Brick center falls in a detector gap; no conversion to parsecs (needs a stellar density model along the line of sight).

## Microlensing note revision and Gaia DR4 check (2026-12-14, analysis/48_gaia_dr4_ml_check.py)

- Gaia DR4 epoch photometry downloads now (DataLink, DATA_STRUCTURE=DATAMODEL_STANDARD). cand2: flag VARIABLE, but 67 G epochs (2014-10 to 2019-10, 28 visits) never more than 0.13 mag above the median; 26% of DR4 neighbors share the flag and its scatter is typical (37th-49th percentile). cand3: not in DR4. cand5: DR4 source at 0.07" with 2 epochs only.
- rnaas/note.tex rechecked and revised (cand5 x1.26 not 1.27; Oct 12 color spread for cand2; AASTeX 7). Details in ml_followup.md.

## Cloud depth model (2026-12-14)

- Goal: turn each cloud's transmission floor (share of F213 < 17.5 stars in front of it, from 41_cloud_floor.py) into a line-of-sight position in parsecs (pc), negative = in front of the Galactic center.
- Code: analysis/43_cloud_depth_model.py (model, runs locally; output out/cmz/cloud_depth_model.json). analysis/42_cloud_depth_data.py (robustness grid, foreground share and leakage from colors, dark-cell location; NOT RUN: the Nexus login in /tmp/invisible_profile_5535_46el4uiw had expired, the hub redirects to the MyST login page and spawn returns 403). 42 was checked end to end on a synthetic catalog (5M stars, 70%-deep 1.8' hole at Sgr B2): it returns 0.26 +/- 0.03 for a true 0.30, and about 1.0 for clear sky.
- Model: nuclear stellar disk (NSD) from Sormani et al. 2022 (MNRAS 512, 1857): roughly exponential, M = 1.05e9 solar masses, scale length 88.6 (+9.2/-6.9) pc, scale height 28.4 +/- 5.5 pc; nuclear star cluster from the same paper (eqs. 3-4). Bar: flat column across the field, line-of-sight scale 0.4-1.0 kpc, normalized so NSD / (NSD + bar) = 0.65-0.85 near l = 0.1, b = -0.1 (Sormani et al. 2022: "70-80%" in the central fields, Portail et al. 2017 bar). Foreground disk share f_fg 0-0.15 (to be measured from blue stars by 42). Luminosity function slope 0.30 +/- 0.05 per mag, distance modulus and 0-0.4 mag extra diffuse extinction on the far side included. Monte Carlo over all of these plus the floor error (Poisson ~0.035 plus 0.05 configuration spread, assumed until 42 runs).
- Model check: a cloud at the center would pass 0.55-0.62 of the stars; a cloud at the near edge of the central molecular zone (CMZ), -150 pc, would pass 0.25-0.38 (0.08-0.22 for the 50 km/s cloud, whose line of sight is dominated by the nuclear star cluster). Bar share of the counts: 0.24-0.40 except 50 km/s (0.11).
- Positions (median, 16th-84th percentile range, f_fg 0-0.15). 3-D CMZ V (Lipman et al. 2026, arXiv 2603.23327, Table 1) in brackets:
  - Sgr C -245 (-580 to -153) pc [-14 +/- 18]
  - 20 km/s -226 (-693 to -118) pc [-43 +/- 19]
  - 50 km/s -4 (-7 to -2) pc [-31 +/- 14]; the tight range is an artifact of the cluster cusp, not real precision
  - Brick -140 (-245 to -85) pc [-75 +/- 26]
  - dust ridge c/d -74 (-128 to -36) pc [-63 to -67 +/- 25]
  - dust ridge e/f -162 (-312 to -100) pc [-92 +/- 30]
  - Sgr B1 -160 (-283 to -105) pc [not listed]
  - Sgr B2 -177 (-305 to -114) pc [-23 +/- 15]
  - Probability of being behind the center: 1% or less for every cloud. With f_fg fixed at 0, distances shrink by about a third (Sgr B2 -124, Brick -95); at f_fg = 0.15 they roughly double (Sgr B2 -266).
- Reading: the near-side verdict is robust to the model (every floor except 50 km/s and c/d is 4 sigma or more below the 0.55 a centered cloud would give). The parsec scale is not: six of eight clouds land at or beyond the near edge of the CMZ (100-250 pc in front), 2 to 17 times farther than 3-D CMZ V, and the order does not match (here Sgr C and 20 km/s are the nearest; in 3-D CMZ V they are among the closest to the center). So the floors are probably biased low, or the model misses a component, by roughly 0.1 in transmission.
- New problem found in 41_cloud_floor.py: its coverage mask drops any 6" cell with fewer than 0.2 x the median all-magnitude count (about 1.5 stars), then dilates 2 cells. That masks opaque cloud cores as "detector gaps" (in the synthetic test it masked the whole hole) and conditions the kept cells on having at least 2 stars, including measurement-half stars. The floors 0.20-0.31 may be partly set by this threshold, and the "Brick center in a detector gap" may be the Brick itself. 42 uses a gentler mask (a cell is a gap only if its 3x3 block holds no star) and reports coverage under both masks.
- Literature: Sgr B2 on the near side is the consensus, not an open question: trigonometric parallax (Reid et al. 2009), X-ray echoes, and 3-D CMZ III (Walker et al., arXiv 2410.17320) and V. Older work (Molinari et al. 2011) placed it behind. Brick: Nogueras-Lara et al. 2021 (A&A 647, L6) and Martinez-Arranz et al. 2022 place it in the CMZ; Zoccali et al. 2021 put it about 1 kpc in front. 3-D CMZ V also uses stellar densities, but from Nishiyama et al. 2013 in a 20' x 20' field at 2' bins, so Roman's 6" coverage of |l| < 1.1 deg is new.
- Verdict on a research note: not yet. Run 42 first (mask fix, color-based foreground and leakage, radius/cut/smoothing grid, dark-cell location); if the floors rise toward 0.35-0.45 and the scale comes into line with 3-D CMZ V, a note on a high-resolution star-count transmission map of the CMZ is reasonable. The Sgr B2 near-side result alone would not be new.
- To resume: log in to the Nexus in a browser, run nexus_restart.py, run 42_cloud_depth_data.py on the Nexus (needs roman_gc/cmz/stars.parquet; about the same memory as 41), copy cloud_depth_data.json to out/cmz/, then `.venv/bin/python analysis/43_cloud_depth_model.py out/cmz/cloud_depth_data.json`.

## Kuiper belt second epoch (2026-12-14)

Goal: find a second night for the dataset K Kuiper belt object (KBO) candidates, mainly the 13 bright ones (K01-K05, K26, K28, K30-K33, K39, K40; K08 added for the 2020 KO54 question). Scripts analysis/45, 46, 47, 49, 50, 51 (51_kbo_itf_link.py; number 48 was taken by another task). Outputs in out/kbo2/ (gitignored).

- **Predicted positions (45_kbo_ranging.py):** statistical ranging from the three stacked Roman positions (two for K02, K08, K28). For each assumed distance (20-90 AU) and radial velocity (+-7 km/s), fit position and rate, add 0.1" noise, keep bound orbits with e < 0.4, perihelion > 20 AU and inclination < 40 deg (K26: 1.5-20 AU, e < 0.6), 3000 orbits per object, two-body propagation. Self-check: the clouds reproduce the Roman positions to 0.35". Typical result: a 38-58 AU, distance 35-50 AU. K26 (moves east): distance 2.9-6.4 AU, a 2.6-14 AU, so not a KBO.
- **Uncertainty (95% radius, K05; range over the other KBO candidates in brackets):** Jul 2019 4.4 deg; Jul 2022 2.4 deg; Jul 2024 67'; Jul 2025 28' (23-59'); Jan 2026 19'; Jan 2027 17' (15-37'); Jul 2027 49' (42-108'); Jul 2028 87'. The region is a strip along the ecliptic, about 4 times longer than wide. K26: 5 deg by Jan 2027, 31 deg by Jul 2027; it is effectively lost.
- **Roman:** MAST lists 20,709 public Roman WFI level 2 exposures per detector up to 2026-12-14. Near the field (RA 280-330, Dec -35 to -5) there are only program 1020 (Oct 25, Dec -30; Nov 29, RA 316-325), 1086 (Oct 9, RA 311-314) and dark exposures (1025, 1039, 1063). None covers any candidate after Oct 1. No later Roman data.
- **Archives searched (46_kbo_coverage.py; exposure lists in out/kbo2/archive_meta/):** NOIRLab Astro Data Archive (Dark Energy Camera (DECam) 21.7k exposures, Mosaic, NEWFIRM), European Southern Observatory (ESO) raw archive (OmegaCAM, VISTA VIRCAM, FORS and others, 55k rows), Canadian Astronomy Data Centre (CADC: Canada-France-Hawaii Telescope (CFHT) MegaPrime 9.6k, Subaru Suprime-Cam 3.7k, Subaru Hyper Suprime-Cam (HSC) 467 to 2016), MAST Hubble (HST, 22.9k) and James Webb (JWST, 1.2k) images. Pan-STARRS (single-epoch r ~22) and VISTA (J ~21) are too shallow for F106 23.4-25.5 (r ~23.7-26); the Legacy Surveys are built from the DECam exposures already in the list. Coverage = share of each ranging cloud inside the field of view, per night.
- **Coverage results:**
  - Since Mar 2025: nothing deep and public. DECam 2025-03-01 (program 2021B-0909, 2 x 35 s r, depth r 22.2) covers 20-30% of the K01, K08, K28, K30, K32, K40 clouds, 1.5 mag too shallow for K05. The same program's 2026 exposures near RA 303 (Nov 29, Dec 5) are proprietary until 2028-05 and equally shallow.
  - 2021-2024: survey single exposures (DECam Local Volume Exploration survey, DELVE 2019A-0305; DECam Legacy Survey 2014B-0404; 90 s, r ~23-24) cover 70-100% of most clouds, but a cloud then is 1.5-3 deg long, and one or two exposures cannot pick out a moving object among the field's faint sources.
  - Deep KBO-search sequences (DECam VR 120-300 s stares: 2018A-0177 Jun 2018, 2019A-0915 Jul 2019, 2021A-0062 Jun and Aug 2021, 2022A-998307 Aug 2022; CFHT 19AC24/19AD94 Jun-Jul 2019, 20AF20 Aug 2020): at most 13-26% of any one cloud, at most 4% for K05 except CFHT 2020-08-15 (16%). HST, JWST, Subaru: under 10%.
  - No image was downloaded: no public image both covers most of a cloud and reaches r ~24 in a sequence long enough to show motion.
- **Minor Planet Center (MPC) Isolated Tracklet File (ITF, 47_kbo_itf.py, 51_kbo_itf_link.py):** the ITF (downloaded 2026-12-14, out/kbo2/dl_itf/) holds the reported but unlinked tracklets of the deep searches above (DECam W84, the New Horizons Subaru search 266, Subaru T09, Pan-STARRS F51). 445 slow tracklets (< 6"/h) in the region since 2010; 34 lie within 15' and 1"/h of some cloud orbit (126 candidate-tracklet pairs). Two-arc orbit fits (Roman plus one tracklet): 60 fit within the noise, but 115 of 126 fits sit at the eccentricity limit (e 0.5) and the same tracklet fits up to 9 different candidates, so two arcs years apart do not test anything. Magnitude-consistent ones: K05 3, K40 5, K08, K28, K30 1 each. Three-epoch test (Roman plus two tracklets from different nights, 116 pairs): no fit; best chi2 729 for 16 values; the 10 best pairs refit from 16 starting orbits each give the same minima. No candidate links to any reported tracklet.
- **Rotation-corrected colors (49_kbo_rotcolors.py, out/kbo2/rotcolors.csv):** model m(t, filter) = m_filter + a shared 2-harmonic light curve, period scan 1.5-48 h, errors scaled to the best fit; color error = full range over accepted periods.
  - Variable (constant model rejected by the Bayesian information criterion, BIC): K05, K40, K04, K03, K01, K31, K33. Their colors shift by up to 0.4 mag. K05: F106-F158 relative to the Sun -0.35 (block means) becomes -0.05 (range -0.10 to +0.08); F106-F146 -0.37 becomes +0.08 (-0.16 to +0.10). The very blue K05 color in 27_k_colors.py was rotation. K33 -0.20 becomes +0.06, K40 -0.09 becomes +0.12. Ranges over accepted periods are 0.2-0.9 mag for K04, K03, K01, K33: their colors are unusable from this night alone.
  - Constant within errors: K39 (F106-F158 rel. Sun -0.03 +- 0.02), K30 (+0.13 +- 0.03), K32 (+0.02 +- 0.04), K28 (0.00 +- 0.04), K02 (F106-F146 0.00 +- 0.02). K26 is marginal (dBIC 7).
  - Reading: after the correction, the F106-F158 colors of the KBO candidates cluster near solar (-0.05 to +0.13). Absolute colors still rest on the commissioning catalog calibration.
- **What would give a second night (50_kbo_2027_plan.py, out/kbo2/plan_2027.csv):** the field is near the Sun now (elongation ~40 deg); it is observable from the ground about April to October 2027, at opposition in late July. One DECam pointing (mid-July 2027: RA 305.9, Dec -19.3) holds on average 89% of each KBO cloud (K05 98%); one HSC pointing 78%. A 3-4 h sequence of 120 s VR or r exposures plus shift-and-stack reaches r ~26 and would recover most of the 12 bright KBO candidates in one night; a second night a few days later gives a linkable arc. Uncertainty grows about 1.7 times per year after that (DECam single-pointing share 70% by Jul 2028), so 2027 is the year to do it. Routes: NOIRLab director's discretionary time (DDT) for DECam in 2027A (May-July), or the 2027B call; Subaru HSC proposal. The MPC can also try linking once the unidentified-object report is submitted (pending SARC verification).

### Cloud depth rerun with the gentler mask (2026-12-14)

- 42_cloud_depth_data.py ran on real data; 43 run locally (out/cmz/cloud_depth_data.json, cloud_depth_model.json).
- The gentler gap mask made floors lower, not higher. Share of stars in front after removing reddened leaks (Tfront): Sgr C 0.08, 20 km/s 0.10, Brick 0.20, Sgr B1 0.23, Sgr B2 0.24, dust ridge e/f 0.27, c/d 0.34, 50 km/s 0.39, Three Little Pigs 0.57 (not dark). Brick coverage within 1' is 0.65 (old mask 0.31): the old mask did cut into the Brick.
- Near side still holds for every dark cloud (P(far) <= 0.03).
- Parsec scale fails: the model says even a cloud 150 pc in front should pass 0.23-0.38, yet most clouds pass less. Distances run to hundreds of parsecs, or hit the model edge (-3000 pc) when the foreground share is 0.15. Likely cause: the model's star mix (too many stars far in front) or a clear-sky reference that is itself partly obscured.
- Decision: idea scrapped by Rob (2026-12-14). No research note on cloud depth. The robust result (all dark central-zone clouds on the near side) agrees with existing work.

## Focus changes and other commissioning events vs our photometry (2026-12-15)

Source: roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets/commissioning-data-considerations (published 2026-12-08). Focus adjusted Oct 3, Oct 8, Oct 12 (no times given; wavefront error 89 nm before the first, 54 nm after). Fine guiding degraded "around Oct 9" (mirror-shift sign error). WFI enclosure warming Oct 9-20. Ice film: throughput drifts a few % per month, 10-15% in F062/F087. Second dryout from Nov 20. Program 1054 is not named.

Our dates: plan 2 (Sep 29-30) before the first adjustment, with the 0.1 Hz oscillation; plan 3 (Oct 7 19:34 to Oct 8 02:58) between Oct 3 and Oct 8, unless the Oct 8 change came before 02:58; plan 4 (Oct 12 00:31-08:18) may straddle the Oct 12 change; plan 5 (Oct 19-20) after final focus. No epoch falls on the Oct 9 guiding problem. Ice changes between plans are gray within a filter and cancel against comparison stars on the same image.

Microlensing candidates (out/lc/ml_vet_phot.csv, local check):
- The Oct 7 to Oct 19-20 change spans both later focus changes, yet agrees across F062/F184/F213 within 0.025 mag. A focus or PSF change hits F062 much harder than F213, so it cannot give a 0.24-0.78 mag change (up to x2 flux) that is equal in all three. Plan 3 is flat within 0.03 over 5 h. The KMT-1867 control on Oct 19-20 matches its model (+0.21-0.22 vs +0.18). Candidates stand.
- Plan 4 has a systematic floor near 0.1 mag. Per filter, in time order (F106 ~01 h, F129 ~04 h, F158 ~06-08 h UTC): cand2 -0.27/-0.22/-0.17; KMT-2105 -0.04/-0.02/+0.03 (opposite direction); cand3, cand5 and KMT-1867 are flat within 0.02. Filter order equals time order, so color-fit error and an Oct 12 focus step during plan 4 cannot be told apart. Do not lean on cand2's Oct 12 value.
- Cand3's Sep 30 point (plan 2, 89 nm wavefront error): F087/F146/F213 = 0.252/0.273/0.290, a 0.04 spread that rises with wavelength (and time). This is the epoch most at risk from PSF systematics.

Tight achromatic list (out/lc/ml_candidates.csv, 421 stars): changes > 0.15 mag are 115 fades vs 21 brightenings (0.15-0.5 mag: 149 vs 20 across bins). Microlensing would give about equal numbers. The fades are fainter (median F213 18.0 vs 17.2) and less achromatic (median filter spread 0.15 vs 0.05 mag; F062 minus F213 +0.13). A larger change in F062 fits a PSF/deblending effect between pre-final-focus Oct 7 and post-focus Oct 19 (neighbor light leaking in on Oct 7), though eclipsing binaries caught in eclipse on Oct 19 would also give fades only. The 38,990-star variable census (Oct 7 vs Oct 19, catalog fluxes) is probably contaminated the same way. Test on the Nexus: fade rate vs neighbor flux within 0.5-1" and vs local PSF width change. Not done (Nexus login expired: /tmp browser profile gone).

### Nexus tests (2026-12-15, analysis/52_focus_crowding.py, 53_psf_vs_date.py)

PSF vs date (53; 2,821 L4 catalogs, every 6th exposure per plan/filter/detector; isolated unflagged stars mag 15.5-18.5, nn_distance > 1"; lc/psf_vs_date.csv). Encircled energy ee = median aper01/aper04 flux:
- Plan 3 (Oct 7-8) vs plan 5 (Oct 19-20): F062 0.526 vs 0.528, F184 0.338 vs 0.338, F213 0.318 vs 0.318. The Oct 8 and Oct 12 focus changes do not show in the PSF core (< 0.3%).
- Before the Oct 3 change: plan 2 (Sep 30) F213 0.307 (3% below Oct); plan 1 (Sep 15-16) F213 0.252, F146 0.302 vs 0.385 in plan 2 (about 20% low; unguided or early).
- Within plan 3 and plan 4, hourly ee varies 0.975-1.005, with the dip in the first hour of each filter sequence in both plans (same pointings): field-dependent, not a step in time. No sign of a focus change during plan 4; cand2's Oct 12 trend is color-fit error, not focus.
- Catalog fwhm is segment-based and dominated by crowding; not usable for this.

Crowding (52; every 3rd lc_out anchor, 8.8M star measurements; lc/focus_crowding_sample.parquet):
- Neighbor light 0.5-1.5": significant changes go from 38-44% fades (isolated) to 54-61% (crowded); median shift about 1 mmag; same in all three filters.
- A plan 5 catalog neighbor within 0.5": 3-10% fades (almost all brightenings); no such neighbor: 73-88% fades. The blend measure comes from the plan 5 catalog only, so catalog confusion (companions found in one epoch's catalog and not the other) produces signed fake changes regardless of focus.
- Verdict: focus is not the cause. The fade excess and much of the 38,990-star census are catalog-confusion artifacts of total-flux-within-0.5" differencing. Image-level forced photometry (candidates 2, 3, 5) is unaffected. Any future census needs forced photometry at fixed positions on both dates.
- Server crashed twice on 2026-12-15: keeping the 8.8M-row table in the kernel, then s3fs file handles not closed in a thread pool (memory climbed to 6.6 GB). Run long jobs as a detached process (nohup) from the kernel and close s3fs files.

### Aperture-flux census (2026-12-15, analysis/54_aper_lightcurves.py, 55_aper_compare.py)

Rerun of 19_lightcurves with the catalog aper02 flux (0.2" radius; romancal radii are 0.1/0.2/0.4/0.8/1.6", not pixels) at each matched star's position on both dates, instead of PSF flux summed within 0.5". Same anchors, 0.1" match, local correction, z and cuts. 30 min run plus slimming on the small server (detached process). Outputs: lc_aper_out/, lc/aper_census.parquet (27,819), lc/aper_census_filters.parquet (per-filter dm).
- Census (|z| >= 5 in >= 2 filters, same sign, unflagged, >= 2 plan 3 exposures, zs < 3): 27,819 stars vs 38,990 before. Overlap 12,905: 46% of the new list, 33% of the old. Two thirds of the old census was catalog confusion.
- Confusion signature gone: fade fraction of significant rows is 0.47-0.61 at every plan 5 blend level (old: 0.03-0.10 blended vs 0.73-0.88 unblended). Significant fraction is still high for heavily blended stars (36% when a neighbor gives > 50% of the light within 0.5"): aperture flux on a bright neighbor's profile is sensitive to position; the >= 2 filter rule limits this.
- Candidates 2, 3, 5: recovered in all three filters, dm -0.79, -0.61, -0.26 (forced photometry: -0.78, -0.58, -0.25). 13 of 14 gold and 326 of 421 tight-list stars kept.
- Known events are measured correctly but cut from the census: KMT-2105 dm +0.19/+0.20/+0.19 (z 10-13), excluded by a plan 3 flag; KMT-1867 F184/F213 +0.21 (prediction +0.18; forced photometry +0.22), excluded because only one plan 3 exposure covers it. The old method's F062 +0.54 for KMT-1867 was a confusion error.
- Fades are 59% of the new census, in every filter combination (F184+F213 0.59, all three 0.59, F062+F213 0.62), rising with amplitude (0.54 at 0.05-0.1 mag, 0.63 at 0.2-0.5, 0.67 at 0.5-1) and toward faint stars (0.61-0.75 at 18-20+). Changes are chromatic (three-filter stars: F062 change 1.8x F213, same for fades and brightenings), as in pulsating red giants. Long-period variables rise faster than they fall, so a random 12-day snapshot catches more fades; that fits about 60% fades. Not tested: a residual systematic (e.g. persistence in plan 3) could also add fades.

### Persistence test (2026-12-15, analysis/56_persistence.py; lc/persistence_targets.parquet)

For every plan 3 and plan 5 measurement of significant rows (|z| >= 5) and equal-size non-variable controls (|z| < 2), per filter, the brightest source (aper16 mag) within 4 px of the same detector pixel in any exposure on that detector in the preceding 3 h. Persistence would raise plan 3 flux (fake fades) or plan 5 flux (fake brightenings). 19 min run.
- Fade fraction of significant rows does not depend on prior exposure. Plan 3: F062 0.47-0.50, F184 0.60-0.63, F213 0.58-0.66 across prior brightness < 12, 12-14, 14-16, 16-17, none. Plan 5 (would lower the fade fraction): F062 0.48-0.61, F184 0.58-0.65, F213 0.59-0.60, no drop after bright sources.
- Fades, brightenings and controls have the same prior-exposure distributions within about 1% in F184/F213.
- Verdict: persistence is not the cause of the fade excess. Limits: aper16 is inflated by crowding (in F213 almost every position had a source "brighter than 17" on it), so the useful bins are < 12 and 12-14; the < 12 bin is small (158-307 rows per filter).
- Side result: the fade excess is in F184/F213 (about 0.60) and not in F062 (0.50). F062 sees mostly less-reddened foreground stars, while F184/F213 variables are mostly bulge red giants, so this fits the pulsating-giant explanation.

## Literature since the data release (checked 2026-12-15)

- arXiv:2612.19240 (Terry, Anderson + 29, GBTDS team, submitted 2026-12-11), "The Roman GBTDS Commissioning Catalog": 57.5M sources, all 8 filters, PSF photometry from program 1054 CAR 910.2-910.5 L2 (includes our Dataset B), Gaia DR3 astrometry; luminosity functions, densities, PSF variation. No variability, proper motions, moving objects, microlensing, VVV, Pa-alpha or extinction maps. Hosted on the Nexus, rges-pit.org/gbtds-commissioning-catalog, Zenodo 10.5281/zenodo.24993197. Usable as an independent photometry/astrometry check.
- No other Roman WFI commissioning science papers, no WFI performance paper, no ATels naming Roman. A promised list of commissioning transients is not linked from the MAST release blog; check candidates 2, 3, 5 against it when it appears.

## Why we missed the Skydex stars, and relaxed selection (2026-12-19)

Skydex (Cao, Cao & Cao 2026, Zenodo 10.5281/zenodo.25146629): 13 published + 7 flagged bulge stars + S00200 microlensing candidate. All 21 are in our lc_out/lc_aper_out tables with matching changes (analysis/57_skydex_locate.py). Our cuts dropped them: F062 required (11; too reddened for F062), psf flag != 0 (6 incl. S00200; flag bit 1 = partial PSF fit box, on 23% of all stars), single Oct 7 exposure (3), old catalog-flux method (their lead).
Relaxed selection on aperture tables, F184 + F213 only, flag bit 1 allowed, n3 >= 1, same sign, |F184-F213 change| < 0.05 + 3 sigma (analysis/58_relaxed_select.py): recovers 23 of 24 (all but BR_13_38, no Oct 19 F213 catalog match). Pool: 32,168 at |dm| >= 0.2, 11,930 at >= 0.3, two thirds fades.
VVV VIRAC2 (analysis/59, 60; per-epoch Ks std as a percentile of field stars of the same Ks): weak. Skydex stars span the 0-77th percentile because low-amplitude giants are near the noise in VVV. At >= 0.3 mag: quiet (< 50th pct) 5,408; plus Roman F213 within 0.4 mag of VVV Ks+1.85 2,691; plus n3 >= 2 1,713 (66 brightenings); plus |ddm| < 0.03 834. Not yet tested: Oct 12 interpolation, Sep 15/30 baseline, VVV 30-day-median scatter (needs VIRAC2 epoch photometry), automated difference-image checks. Products: out/relaxed/.

## Vetting the relaxed pool: forced photometry, Oct 12, September, VVV (2026-12-19/20)

Scripts 61-66. Targets: 6,222 relaxed-pool stars (|dm213| >= 0.3, F184/F213 agree, VVV-quiet or unmatched) plus 26 controls (21 Skydex, our 3, KMT-1867, KMT-2105).

- **Batch forced photometry (61):** r = 2 px apertures on every plan 1-5 image covering a target (11,099 images, 3 h at 4 threads), 40 isolated comparison stars per target, 2 px offset apertures for centering. Evaluation (62, vectorized): same-filter changes vs the plan 3 median; plan 4 from a color prediction fitted to the comparisons.
- **Plan 5 flagged pixels:** masking any DQ bit-1 pixel in the aperture lost half the pool on Oct 19. Rerun with flagged pixels kept in the aperture (MASK_AP=0, ONLY_PLAN=5; count in `nfl`). Stars with flagged aperture pixels are 2,428 fades vs 135 brightenings, and their catalog changes agree with the unmasked photometry. Clean stars (nfl = 0): catalog brightenings mostly not confirmed (forced change 0.34 mag smaller). The flagged pixels fake fades; this is most of the remaining fade excess in the aperture census. Cut: nfl = 0.
- **Plan 4 color prediction is chromatic for very red stars:** candidate 2 gives -0.47/-0.34/-0.20 in F106/F129/F158. Only F158 is used, and only to reject an Oct 12 dip.
- **Cuts (65), pool left after each:** forced F184/F213 agree, |dm| >= 0.25: 2,204; forced agrees with catalog within 0.10: 1,834; F062 agrees where well measured: 1,735; centering |ax|,|ay| < 0.3: 242; Oct 7 steady: 226; no Oct 12 dip: 222; September not brighter: 221; no flagged pixels: 129; VVV 30-day scatter < 0.09 and excursion < 0.25: 92.
- **Controls:** 19 of 26 pass. Fail: B2_10_17, B2_12_24, KMT-1867, KMT-2105 (|dm| < 0.25 or no Oct 19 value); B2_25_15, BR_17_42 (off-center change in the offset apertures); B2_17_24 (F184/F213 disagree, flagged pixel, VVV scatter 0.135).
- **Short list:** 92 pool stars, 6 of them Skydex stars, so 86 new (53 brightening, 33 fading). `out/relaxed/vet_shortlist_pool.csv`; cutout sheets (F213 Oct 7, Oct 19, difference) in `out/relaxed/cutouts/`.
- **Strongest new:** tid 3825 (266.174, -29.215; F213 16.5) -2.49 mag F213/F184, Oct 12 only -0.36 (rising fast); tid 5867 (268.639, -28.255; F213 17.2) -1.62/-1.60/-1.56 in F213/F184/F062, achromatic; tid 6173 (264.995, -28.769; F213 17.0) fades +1.00/+1.01/+1.00, Oct 12 +0.66. Cutouts of 3825 and 5867 show clean isolated brightenings.
- **Limits:** raw stamp differences (no PSF matching) are dipole-dominated at 0.3 mag, so by-eye vetting is decisive only above about 0.5 mag (14 new stars). Many short-list stars are fainter than VVV's limit (no history). Not yet checked against OGLE/KMTNet alerts or Skydex's full finding list.
- **Prior-report check, 14 strongest new (|dm| >= 0.5), 2026-12-20 (67):** no OGLE or KMTNet 2026 alert within 60" (nearest: tid 5867 at 62" from KMT-2026-BLG-1205, tid 6173 at 147" from KMT-2026-BLG-0219); no SIMBAD object within 5.4"; no VSX or Gaia DR3 variable within 2"; no match within 3" in the Skydex repo (24,327 files, pulled 2026-12-20). Skydex Zenodo data files not rescanned for these. Table: out/relaxed/shortlist_followup.csv.
- **PSF-matched difference cutouts (68), 2026-12-20:** Oct 19 F213 resampled onto the Oct 7 grid through both WCSs, then a 7x7 kernel plus constant fitted over an 81x81 px stamp with the target masked. Raw-subtraction dipoles disappear. Nearly all 92 short-list stars, down to 0.3 mag, now show a single one-signed residual on the target; leftover structure sits on saturated neighbors, cosmic rays or diffuse background (tid 5649: banding across the stamp, doubtful). Pages: out/relaxed/diffpages/diff_00..11.png (sorted brightest change first).

## Vetting the 11 strongest new relaxed-pool stars (2026-12-22, analysis/69-73)

Full table and reasons: `relaxed_vetting.md`.
- **Correction:** `m213` in the relaxed-pool tables is the Oct 19 magnitude. tid 6173 was 15.99 on Oct 7 and 16.97 on Oct 20, against 17.19 in VVV: it returned to its VVV level and did not fade below it. The "0.7 mag below VVV" reason for dropping Candidate 6 is wrong. F213 magnitudes quoted above for tids 3825, 5867 and 6173 are also Oct 19 values.
- **Good candidates:** 3006 (rise and fall), 5498 and 628 (decline only). **Possible:** 5065, 2354, 2075, 4579, 2965. **Doubtful:** 5504, 2799. **Not microlensing:** 2022 (0.6 mag below VVV on Oct 7, back to normal by Oct 12).
- F213 (AB) minus VVV Ks (Vega) measured per field: 1.95 to 2.02, not 1.85.
- ESO SODA gives VVV pawprint cutouts (about 1 min each). VSA GetImage stalls under parallel requests. ATel blocks fast scans.

## Archive check of the nine candidates and rerunnable pipeline (2026-12-22, analysis/74-79, rpaths.py)

Details: `archive_check.md`, `reproduction.md`, README "Reproducing the microlensing note".
- **Public photometry after Oct 20 or between the Roman dates:** none for any candidate (Roman, OGLE, KMTNet, ZTF, Rubin). MOA not reachable, ATel skipped.
- **Euclid Q2 (March 2025) covers Candidates 2 and 3 of the note (cand3, cand5):** 0.39 and 0.27 mag fainter than on Oct 7; none of 660 and 324 comparison stars deviates that much. With this baseline, Candidate 2 has tE 12-17 d (was 12-195). Candidates 7-9 gain nothing.
- **Undocumented cut found:** the 6,222 vetting targets were those with no VIRAC2 match, or quiet and within 0.5 mag of Ks + 1.85 on **Oct 19** (`m213` again). Stars at their VVV level on Oct 7 that brightened by over 0.5 mag were dropped; four such brightenings were never tested (list in `archive_check.md`).
- **The four dropped stars, tested 2026-12-22 (80_dropped_four.py):** three pass (265.38028 -29.40392; 265.67063 -29.48275; 266.81142 -29.04987): 0.79, 0.61 and 0.71 mag brighter in F213 by Oct 19, same in F184, from their quiet VVV level. The fourth is saturated.
- The figure script now reads `rnaas/roman_photometry.csv`. Its chi2 for Candidates 1 and 3 round to 5.8 and 5.2; the note said 5.7 and 5.1 (corrected).
- The microlensing scripts take their folders from ROMAN_GC_WORK and ROMAN_GC_SCRATCH. On the Nexus: clone the repository, set ROMAN_GC_WORK to the roman_gc folder, run from the project root (the copies `_19.py`, `lc19.py`, `_22.py` there are no longer used, except by 21, 32 and 37).

## Checks on the twelve candidates (2026-12-22, analysis/81-88)

Details: `candidate_checks.md`.
- **Skydex eclipsing-binary template star 1.82" from Candidate 10:** steady to 0.02 mag between Oct 7 and Oct 19, at most 0.6% of its light in the aperture. Not the cause.
- **Control lists:** the catalog stages alone give as many split-night targets (2,477) as real ones (2,449) in the same fields; the image cuts remove them. Expected single-night fakes: about 6 or 7 of the 92 short-list stars, 0.7 of the 16 at 0.5 mag or more.
- **Centroids:** changed light within 27 mas of the star's own centroid for all twelve, F213 and F184.
- Large downloads now sit in `out/.cache/` (the home backup skips folders named `.cache`), linked from their old places.
