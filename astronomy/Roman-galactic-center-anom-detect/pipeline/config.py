"""Shared configuration for the Roman Galactic Center pipeline."""

CONFIG = {
    'programs': [910, 1054],          # Dataset B (910.3-910.5); 1054 shared with Dataset J
    'program_category': ['COM'],      # commissioning programs are excluded from MAST search by default
    'filters': ['F062', 'F106', 'F129', 'F158', 'F184', 'F213'],
    'detectors': [f'WFI{i:02d}' for i in range(1, 19)],
    'catalog_suffix': '_cat',         # L4 source catalogs (Parquet)
    'query_timeout': 300,             # seconds; MAST Roman search was slow at launch
    'vvv_match_radius': 0.5,          # arcsec
    'anomaly_percentile': 1,
}

DATA_DIR = 'data'
PLOT_DIR = '../figs/pipeline'
