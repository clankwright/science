#!/usr/bin/env python3
"""Step 1: Query MAST for Roman Galactic Center commissioning observations
and download the L4 source catalogs (small Parquet files).

Images (L1/L2) are not downloaded: Dataset B is several TB.
"""

import os
import sys
import pandas as pd
from astroquery.mast import MastMissions, conf
from config import CONFIG, DATA_DIR

conf.timeout = CONFIG['query_timeout']
os.makedirs(DATA_DIR, exist_ok=True)
CAT_DIR = os.path.join(DATA_DIR, 'catalogs')
os.makedirs(CAT_DIR, exist_ok=True)

COLS = ['program', 'execution_plan', 'visit_id', 'optical_element', 'detector',
        'productLevel', 'exposure_time', 'exposure_start_time']

missions = MastMissions(mission='roman')


def query_program(program):
    """Query one program, one detector at a time to keep requests small."""
    frames = []
    for det in CONFIG['detectors']:
        obs = missions.query_criteria(
            program=program,
            detector=det,
            program_category=CONFIG['program_category'],
            select_cols=COLS,
        )
        print(f'  program {program} {det}: {len(obs)} rows', flush=True)
        if len(obs):
            frames.append(obs.to_pandas())
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def main():
    obs_path = os.path.join(DATA_DIR, '01_observations.csv')
    if os.path.exists(obs_path):
        df = pd.read_csv(obs_path)
        print(f'Loaded {len(df)} cached observations')
    else:
        df = pd.concat([query_program(p) for p in CONFIG['programs']], ignore_index=True)
        if df.empty:
            sys.exit('No observations returned. Check MAST status and program IDs.')
        df.to_csv(obs_path, index=False)
        print(f'Saved {len(df)} observations to {obs_path}')

    for col in ['program', 'execution_plan', 'optical_element', 'productLevel']:
        if col in df:
            print(df[col].value_counts().to_string(), '\n')

    # Fetch L4 catalogs for each observation
    obs = missions.query_criteria(
        program=CONFIG['programs'],
        program_category=CONFIG['program_category'],
        select_cols=COLS,
    )
    products = missions.get_product_list(obs)
    cats = missions.filter_products(products, file_suffix=CONFIG['catalog_suffix'])
    total_mb = cats['size'].sum() / 1e6
    print(f'{len(cats)} catalog files, {total_mb:.1f} MB')

    for row in cats:
        fn = row['filename']
        dest = os.path.join(CAT_DIR, fn)
        if os.path.exists(dest):
            continue
        tab = missions.get_product(fn)
        tab.to_pandas().to_parquet(dest, index=False)
        print(f'  saved {fn}', flush=True)


if __name__ == '__main__':
    main()
