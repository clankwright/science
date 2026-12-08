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

## Setup

```
pip install -r pipeline/requirements.txt
cd pipeline && python 01_query_mast.py
```

Needs astroquery >= 0.4.12.

## References

- [Roman Commissioning Datasets](https://roman-docs.stsci.edu/roman-news-hub/roman-commissioning-datasets)
- [Roman Data Access FAQ](https://roman-docs.stsci.edu/roman-news-hub/roman-data-access-faq)
- [The Roman Archive in MAST](https://roman-docs.stsci.edu/data-handbook/accessing-wfi-data/the-roman-archive-in-mast)
- [Roman Research Nexus](https://roman-docs.stsci.edu/data-handbook/roman-research-nexus)
