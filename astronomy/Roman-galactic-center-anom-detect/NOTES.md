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
