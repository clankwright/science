# Plan: three Roman searches on the Roman Research Nexus (2026-12-22)

**Pilot done 2026-12-23: see `remote_pilot.md`.** Its measured times replace the table below: 5 credits for one pass of search 2 (F213, F184), 4.5 for search 1, 2.5 for F062; about 12 in all, or 18 with fakes and reruns.

**Search 2 in F213 and F184 done 2026-12-23 (about 3 credits): see `full_search.md`.** Search 1 and F062 have not been started. The time estimates below replace the first draft's guess of 2 CPU-minutes per image pair.

## Time and credits per job (updated 2026-12-22 after a timing test)

| Job | One plain pass, from measured speed | Expected in practice (guess: 2 to 3 times) | Credits (guess) |
|---|---|---|---|
| Pilot | about 10 min | 2 to 4 h, mostly debugging | 1 to 2 |
| Search 2, F213 and F184 | 6.9 h | 14 to 21 h | 7 to 10 |
| Search 1, both nights | 8.5 h | 17 to 26 h | 9 to 13 |
| Search 2, F062 | 3.4 h | 7 to 10 h | 3.5 to 5 |
| Total | 19 h | 40 to 61 h | 20 to 30 |

Hours are wall-clock on the 8-CPU server.

- **Measured** (`analysis/89_dia_timing.py`, real files, 8 pairs at once): 3.3 s per F213 pair with 36% overlap, 6.3 s per F146 pair with full overlap, including reading both files from S3. One pair alone took 14 s and 24 s. Eight jobs used little of the 64 GB.
- **Counted from the footprints:** 4,619 overlapping pairs per filter between Oct 7 and Oct 19, equal to 1,081 full detectors; 3,780 usable F146 frames on Sep 29-30 and 1,080 on Sep 15-16.
- **Guessed:** the factor of 2 to 3. The test leaves out fake stars, light-curve fits, a proper noise model and reruns. It flagged 18,000 and 104,000 peaks per pair, so the noise model needs real work. The eight test jobs read the same files, so a full run may read more slowly.

## The machine

The Roman Research Nexus is the Space Telescope Science Institute's cloud JupyterLab service, used by this project since 2026-12-09. It is not an ssh host.

| | Small | Medium |
|---|---|---|
| CPU, memory | 2 vCPU, 16 GB | 8 vCPU, 64 GB |
| Credits per hour | 0.126 | 0.504 |
| Hours from 30 credits | 238 | 60 |

- **Credits:** 30 per individual account, refilled 1 per day up to 30, charged for all the time the server is on, busy or not. No GPU: GPU and larger servers are for team accounts (new 2026 teams get 500 credits by default; needs approval).
- **Storage:** about 10 credits per TB per day; data leaving the Nexus costs 84 credits per TB; data coming in is free. `/home/jovyan/work` is wiped at restart; `/home/landonmutch/roman_gc` persists.
- **Terms:** Roman science only, no commercial use.
- **Data:** program 1054 images and catalogs are read straight from the public bucket `s3://stpubdata/roman/public/1054/` (L2 images, L4 catalogs, L3 mosaics). L1 ramps come from MAST only.
- **Software:** kernel `romannexus-2026.3` (has roman_datamodels).
- **Used before for:** asteroid and streak searches, the 28,000-variable census, and all forced photometry behind the note. Measured speeds on it: 11,099 images of forced photometry in 3 h with 4 threads; 1,512 images each differenced against two others (no kernel) in 3.7 h on Small.
- **Access:** set up in `tools/nexus_run.py` (also `nexus_put.sh`, `nexus_pull.py`, `nexus_restart.py`, `nexus_stop.py`), steps in `HANDOFF.md`, "Nexus access". It reuses a signed-in browser profile plus a saved cookie file in `~/.cache`.
- **State on 2026-12-22 (Rob signed in):** no server was running. The 8-CPU server gave 8 CPUs, 62 GB and 133 GB of temporary disk; the home folder has no visible limit. `roman_gc` still holds 35 GB, 19 GB of it in `cats_trk`, costing under 0.1 credit a day.
- **Credits:** the dashboard shows use, not a balance: 12.1 used since Dec 8 (11.1 server, 0.4 downloads, 0.5 storage), not yet counting the timing test (about 8 minutes, under 0.1). With 1 per day refilled, the balance should be at or near the 30 cap.
- **Maintenance:** the Nexus announces updates on Dec 23, 7:00 to 8:00 AM (time zone not stated). Do not run through it.

## Shared engine

All of searches 1 and 2 need one new piece: a whole-detector difference-imaging function.

1. Read image and flags from S3; resample onto the reference grid through both WCSs (as in 68 and 83).
2. Fit a kernel per detector tile (as 83, which does one 400-pixel tile), or use an existing package (sfft or HOTPANTS) if the pilot shows it is better. Installing a package needs Rob's go-ahead.
3. Subtract, make a noise-scaled map, find sources of either sign, reject flagged pixels, saturated-star halos and spikes (rules from 06, 17).
4. Add fake stars to the images before step 2 to measure what is recovered.
5. Save only detections, small stamps and per-tile statistics. Never store resampled images.

Controls from the start: sign-flipped detections, same-night pairs and time-shuffled frames, pushed through every cut. `candidate_checks.md` shows why: catalog-level cuts alone let as many false changes through as real ones.

## Search 1: short events in the F146 sequence

- **Data:** 6 fields of 0.28 deg2 (1.7 deg2). Sep 29-30: 37 frames per field over 5.7 h, 3,996 detector images. Sep 15-16: 10 frames per field over 1.4 h, 1,080 images. In a check of 120 random images per night, all of Sep 15-16 and 95% of Sep 29-30 were public; the missing ones were all of the special "IM_DIAGNOSTIC" type (216 images), so expect about 3,780 usable. About 215 to 300 MB each, 1.1 to 1.2 TB, streamed.
- **Timing is not continuous.** Each field was seen in bursts of 5 frames (82 s apart) every 47 minutes for 4.3 h, then in pairs every 21 minutes. Events of about 1 to 5 h are covered well; one lasting a few minutes would usually fall in a gap.
- **Steps:** build a reference per field and detector from the median of all frames (dithers are under 0.4"), subtract each frame, photometer every source and every residual, fit a point-lens curve against flat and slope models, require at least two bursts, check Sep 15-16 for repeats, then inspect pixels. Injections: event time 0.3 to 10 h, several impact parameters and finite source sizes, magnitudes 17 to 24.
- **Cost:** see the table at the top.
- **Expected yield:** published forecasts for the full bulge survey are about 250 free-floating planets (Johnson et al. 2020) to roughly 1,000 (Sumi et al. 2023; figure from memory, to be checked) in about 430 days over a similar area. Scaled to 5.7 h that is **0.1 to 0.6 events**, less with the gaps. A null result is the likely outcome.
- **Upper limit:** no events would give a rate limit of roughly 5 to 20 times the forecasts. It would not test them.
- **Already done by others (Skydex clone, 2026-12-22):** the same search on the LMC (18 detectors, event time 5 to 80 min) and on M13, both with limits; eclipsing binaries, RR Lyrae, periodic variables and dips on this bulge sequence. No short-brightening search of the bulge sequence found there. A web search did not find one either, nor the Rubin and Szapudi LMC paper itself (Skydex cites it as arXiv:2612.34368).
- **Main risks:** flares and short-period variables look like short events; low yield; someone publishes first.
- **Publishable result:** one event with a clean single-lens shape in pixels would justify a full paper. A null gives a short research note with the first bulge limit from Roman.

## Search 2: every pixel of every repeated epoch

- **Data:** filters with a second date: F213 (Sep 15, Sep 30, Oct 7, Oct 19), F184 and F062 (Oct 7, Oct 19), F087 (Sep 15, Sep 30). F106, F129 and F158 exist on Oct 12 only, so they cannot be differenced across dates; they serve as forced photometry of detections. Core set: Oct 7 and Oct 19 in F213 and F184, 4,032 images, about 0.8 TB; F062 adds 2,016.
- **Steps:** difference each of the 1,008 Oct 19 images (F213, F184) against the overlapping Oct 7 images; keep changes seen in both filters at the same place within 0.05"; forced photometry on all dates; then the existing chain (61, 62, 65 cuts, 63 VVV history, 67 prior reports, 83 centroids).
- **Tests:** the twelve candidates, the 92-star list, the 26 control stars, and Cao et al.'s lead Roman J175114.97-290014.5. Completeness from fake stars added at 0.2 to 3 mag of change, F213 15 to 21, at random places and on top of catalog stars.
- **Cost:** 9,238 image pairs in F213 and F184, 4,619 more in F062; see the table at the top.
- **Main risks:** Oct 19 has one exposure per filter, so a bad pixel cannot be checked against a second frame in that filter; the two-filter rule and fakes at the same detector position are the guard. Saturated stars near the Galactic Center leave holes. Oct 7 dithers fall on different detectors, so kernels vary.
- **Publishable result:** a variable and event list with a measured completeness and false rate, which neither the note nor the Skydex search has over every pixel. New microlensing candidates are likely, since the present search needed a clean catalog match at every step.

## Search 3: fast stars near Sgr A*

- **Data:** Roman L4 catalogs only: F213 and F184 from Oct 7 and Oct 19 within about 1 degree of Sgr A* (a few hundred files, about 8 MB each for the needed columns), VIRAC2 positions and motions (VVV, 2010-2019) and Gaia DR3, all public. A few GB, so **it runs on the desktop, not the Nexus**.
- **Scale:** at 8.2 kpc, 1,000 km/s is 26 mas per year, or about 0.3" between VVV's mid-epoch (about 2014-15) and Roman (2026.8). VVV pixels are 0.34", so in this crowding a star that moved 0.3" is easily confused with a neighbor.
- **Steps:** put Roman on Gaia's frame per detector; compare with VIRAC2 positions carried forward to 2026.8; look for stars whose motion disagrees with or extends VIRAC2; test with stars shifted to random places; check matches in color and brightness; inspect pixels. The deeper public GALACTICNUCLEUS survey may be a better first epoch near the center; its coverage and date must be checked first.
- **Already done by others:** Luna et al. (arXiv:2401.05630) used VIRAC2 and Gaia for high-velocity stars toward the bulge.
- **Main risks:** false matches; distances unknown, so a nearby star looks like a fast distant one; no radial velocities.
- **Publishable result:** Roman confirmation or rejection of the published high-velocity candidates that fall in our footprint. That is a small, clear paper and a better first aim than a blind search.

## Order

| Step | Where | Credits (est.) | Stop if |
|---|---|---|---|
| 0. Sign in, check disk, leftover files, speed | Nexus Medium | under 0.1 | done 2026-12-22 |
| 1. (done 2026-12-23, 0.3 credits) Pilot of the shared engine: one F146 detector with all its frames, one Oct 7/Oct 19 field position in F213 and F184, with fakes | Nexus Small, then Medium | 1 to 2 | fakes at 0.3 mag, F213 = 18 are not recovered, or cost is over twice the estimate |
| 2. Search 2, F213 and F184 | Nexus Medium | 7 to 10 | |
| 3. Search 1 | Nexus Medium | 9 to 13 | |
| 4. Search 2, F062 | Nexus Medium | 3.5 to 5 | |
| Search 3, starting with the published candidates | desktop, alongside | 0 | none of them is in the footprint |

Total about 20 to 30 credits: about one full balance, with 1 more per day. Candidate vetting, light-curve fits, VVV and Gaia queries, figures and writing stay on the desktop; only tables and stamps are copied back (under 10 GB, under 1 credit).

**Start with search 2, after the pilot.** It is the one most likely to find something. It fixes the known weakness of the published search and gives the false-positive and completeness figures a follow-up paper needs. It uses the same engine as search 1, so search 1 costs little extra work afterwards. Search 1 has the bigger prize but an expected yield below one event. If being first matters more than yield, swap steps 2 and 3; the pilot covers both.

## Running rules

- Rob approves the pilot, and then each full run, before it starts.
- One heavy job at a time; checkpoint every detector, so a restart loses nothing (the server ran out of memory twice before).
- Do not list the whole S3 bucket.
- Copy results back daily; stop the server when a run ends (`tools/nexus_stop.py`).
- Code goes in `analysis/`, starting at 89.

## Sources

[Nexus compute resources](https://roman-docs.stsci.edu/data-handbook/roman-research-nexus/compute-resources), [accounts and credits](https://roman-docs.stsci.edu/data-handbook/roman-research-nexus/accounts-and-credit-allocations), [terms](https://roman.science.stsci.edu/hub/static/external/terms_and_conditions.html), [Johnson et al. 2020](https://arxiv.org/pdf/2006.10760), [Luna et al.](https://arxiv.org/pdf/2401.05630), Skydex repository at d781db09, and `NOTES.md` for speeds and past runs.
