# Roman Galactic Center Anomaly Detection

Search Nancy Grace Roman Space Telescope commissioning data of the Galactic Center for objects that moved, appeared, vanished, or varied, by cross-matching Roman source catalogs against the VVV (VISTA Variables in the Via Lactea) survey.

## Data

- **Roman commissioning Dataset B**: Galactic Center and Bulge Region Imaging, programs 910.3 to 910.5 (PID 1054 shared with Dataset J). 252 visits, 588 exposures of 60 s, filters F062, F106, F129, F158, F184, F213, taken 2026-10-07 to 2026-10-20. Public in MAST since 2026-12-08.
- **Roman commissioning Dataset J**: GBTDS short time series of the bulge.
- **VVV / VVVX**: VISTA near-infrared multi-epoch survey of the bulge and southern plane, 2010 to 2015 (VVV) and later (VVVX). Gives a 10 to 15 year baseline.

Products used: L4 source catalogs (Parquet) first; L2 calibrated images only for candidate vetting. Full L1/L2 for Dataset B is several TB, so image work runs on the Roman Research Nexus, not locally.

## Targets

1. **High proper motion objects**: nearby brown dwarfs and cool stars hidden in the crowded plane, missed by WISE-era searches.
2. **Large-amplitude changes between VVV and Roman**: eruptive young stars, long-period variables, old novae, disappearing stars (failed supernova candidates).
3. **Short-timescale variables within the 2-week Roman baseline**: eclipsing binaries, flares, dwarf nova outbursts.

## Method

Same shape as [Gaia-light-curve-anom-detect](../Gaia-light-curve-anom-detect/):

1. Query MAST for Dataset B products; pull L4 catalogs.
2. Merge per-visit catalogs into per-source multi-epoch tables.
3. Cross-match with VVV; compute motion, color, and variability features.
4. Isolation Forest / One-Class SVM anomaly detection.
5. Cross-match candidates with VSX and SIMBAD; drop known objects.
6. Vet survivors on L2 cutouts; reject artifacts and blends.

## Caveats

- Commissioning data has known calibration issues. Read the [Commissioning Data Considerations](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets) before trusting any detection.
- Crowding drives false matches. Vetting is most of the work.
- TESS is useless here (21 arcsec pixels); Gaia coverage is sparse behind the dust.

## Reproducing the microlensing note

The note is `rnaas/note.tex`. All data are public and need no login. Run everything from this folder.

### Setup

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt        # pinned; requirements-lock.txt lists every package (Python 3.14)
export ROMAN_GC_WORK=/path/with/space  # large intermediate files; default ./work. ROMAN_GC_SCRATCH: catalog cache
```

`pipeline/requirements.txt` is the older unpinned list for the asteroid work.

### Data sources

| Data | Where | Used for |
|---|---|---|
| Roman program 1054, L4 catalogs and L2 images | MAST; read from `s3://stpubdata/roman/public/1054/` (anonymous) | Everything |
| Roman exposure lists | MAST Roman search (`astroquery`) | Footprints, dates |
| VVV VIRAC2 sources and light curves, VVV images | ESO TAP (`safcat.VVVX_VIRAC_V2_*`) and SODA | 2010-2019 brightness |
| Euclid Q2 Galactic Bulge Survey | IRSA, `s3://nasa-irsa-euclid-q2/` | March 2025 brightness of Candidates 2 and 3 |
| OGLE EWS, KMTNet 2026 event lists | Survey web pages | Prior reports |
| VSX, Gaia DR3 variability, SIMBAD | VizieR (CfA) and SIMBAD (Harvard) mirrors | Prior reports |
| Cao et al. 2026 | Zenodo 10.5281/zenodo.25146629 and the Skydex repository | Control stars, prior reports |

Photometry of the twelve candidates: Zenodo [10.5281/zenodo.25547245](https://doi.org/10.5281/zenodo.25547245) (version 4), the same table as
`rnaas/roman_photometry.csv`. 10.5281/zenodo.25219100 always points to the latest version.

### Level 1: fits, Figure 1 and the PDF (1 minute, no downloads)

```
python analysis/30_ml_note_fig.py                       # rnaas/roman_photometry.csv -> fits (printed), rnaas/fig1.pdf and .png
cd rnaas && tectonic note.tex                           # or pdflatex, twice; aastex701.cls is included
```

### Level 2: candidate list from stored measurements (1 minute, no downloads)

```
python analysis/76_pool_tables.py restore               # data/selection_inputs/ -> out/relaxed/
python analysis/76_pool_tables.py targets               # 11,930 stars -> 6,222 targets + 26 controls
python analysis/76_pool_tables.py vlc
python analysis/65_vet_select.py                        # cuts, with the count after each -> 111 stars
python analysis/76_pool_tables.py short                 # 92 stars, 86 of them new
python analysis/73_new11_fit.py                         # lens fits of the 14 strongest, with the VVV level
```

`targets` contains a known flaw that is kept because the published list comes from it: see `archive_check.md`.

### Level 3: from the raw catalogs and images (hundreds of GB read, a day or more; use a machine in AWS us-east-1)

```
python analysis/75_observation_lists.py                 # exposure lists (MAST is slow)
# first search (Candidates 1 to 3)
python analysis/19_lightcurves.py                       # Oct 7 to Oct 19-20 change of every star
python analysis/20_microlensing.py                      # 421 tight, 14 final (ml_gold.csv)
python analysis/22_ml_vet.py                            # image photometry
python analysis/23_ml_jdates.py                         # Candidate 2 on Sep 30
# second search (Candidates 4 to 12)
python analysis/54_aper_lightcurves.py                  # same, 0.2" apertures
python analysis/58_relaxed_select.py                    # F184 + F213 only
python analysis/76_pool_tables.py pool
python analysis/59_virac_pool.py                        # VVV matches
python analysis/60_virac_filter.py
python analysis/76_pool_tables.py targets
# image photometry, 11,099 images, about 3 h. Oct 19-20 (plan 5) keeps flagged pixels in the aperture and counts them
for p in 1 2 3 4; do ONLY_PLAN=$p python analysis/61_batch_forced.py 4; done
ONLY_PLAN=5 MASK_AP=0 python analysis/61_batch_forced.py 4
python analysis/62_batch_eval.py
python analysis/63_virac_lc.py; python analysis/64_virac_controls.py
python analysis/76_pool_tables.py vlc
python analysis/76_pool_tables.py nfl
python analysis/65_vet_select.py; python analysis/76_pool_tables.py short
# photometry table of the note
python analysis/77_photometry_csv.py
```

`python analysis/79_check_subset.py census` and `... photometry` rerun these steps for the field of one star and compare with the stored results.

### Checks on the candidates

```
python analysis/69_new11_absphot.py                     # Oct 7 and Oct 19-20 magnitudes, F213 - Ks offset
python analysis/70_vvv_cutouts.py; python analysis/71_vvv_forced.py     # VVV images (about 1 min each), PSF photometry
python analysis/29_ml_followup.py                       # OGLE, KMTNet, SIMBAD, VSX, Gaia, later Roman data
python analysis/72_new11_reports.py SKYDEX_REPO         # the same for the second search, plus a clone of the Skydex repository
python analysis/80_dropped_four.py targets           # then 61, 62 in a separate ROMAN_GC_WORK, then stages vvv, reports, fit
python analysis/74_euclid_baseline.py; python analysis/78_euclid_fit.py # March 2025 brightness of Candidates 2 and 3
```

Results: `relaxed_vetting.md` (second search), `ml_followup.md` (first search), `archive_check.md` (other archives, Euclid). What a rerun reproduced: `reproduction.md`. Failed downloads are skipped with only a `retry` line: rerun 19, 54 and 61 until none is missing.

Scripts not listed here (asteroids, Kuiper belt, dust maps, blink viewer) belong to other parts of the project. They still use paths of the
Roman Research Nexus account they ran on.

### Checks on the twelve candidates (`candidate_checks.md`)

Needs the exposure lists of 75 in `$ROMAN_GC_WORK`. Scripts 83, 84 and 87 read the image footprints from `out/vet4/vet61/exposures.csv` (written by 61). About 20 GB of downloads go to `out/checks/`.

```
python analysis/81_get_images.py                          # images listed in out/checks/jobs.csv (copy it from data/checks/)
for n in $(seq 12); do python analysis/83_centroids.py $n; done; python analysis/88_centroid_table.py
python analysis/84_c10_neighbor.py
python analysis/82_null_catalogs.py 11                    # catalogs; the published run used fields 0-8, 26 and 27 of the random order
python analysis/85_null_lists.py tables 0 11; for s in select virac targets; do python analysis/85_null_lists.py $s; done
python analysis/86_null_stored.py
python analysis/87_null_images.py jobs 12; python analysis/87_null_images.py more 9 7      # the list used: data/checks/null_jobs.csv
python analysis/81_get_images.py out/checks/null_jobs.csv out/checks/nullimg
for s in measure count vlc count; do python analysis/87_null_images.py $s; done
```

## References

- [Roman Commissioning Datasets](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets)
- [Roman Data Access FAQ](https://roman-docs.stsci.edu/roman-news-hub/roman-data-access-faq)
- [The Roman Archive in MAST](https://roman-docs.stsci.edu/data-handbook/accessing-wfi-data/the-roman-archive-in-mast)
- [Roman Research Nexus](https://roman-docs.stsci.edu/data-handbook/roman-research-nexus)
