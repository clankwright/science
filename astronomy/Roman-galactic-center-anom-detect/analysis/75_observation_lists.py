"""Exposure lists of program 1054 from MAST: one row per exposure and detector, with footprint and start time.
Query one detector at a time (the service is slow for large requests). Usage: python analysis/75_observation_lists.py [plans, default 1 2 3 4 5]
Output: $ROMAN_GC_WORK/obs_1054_plan<N>_all.csv
"""
import sys, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from astroquery.mast import MastMissions, conf
from rpaths import W
conf.timeout = 300
COLS = ['program', 'execution_plan', 'optical_element', 'detector', 'productLevel', 'exposure_time', 'exposure_start_time', 'ma_table_name', 'fileSetName', 's_region']

def one(a):
    p, k = a
    for i in range(3):
        try: return MastMissions(mission='roman').query_criteria(program=1054, execution_plan=p, detector=f'WFI{k:02d}', program_category=['COM'], select_cols=COLS, limit=50000).to_pandas()
        except Exception as e:
            if i == 2: raise

for p in map(int, sys.argv[1:] or '12345'):
    with ThreadPoolExecutor(3) as ex: T = pd.concat(ex.map(one, [(p, k) for k in range(1, 19)]), ignore_index=True)
    T = T[T.fileSetName.astype(str).str.match(r'r01054\d+_\d{4}_wfi\d\d_f\d+$')].drop_duplicates('fileSetName').sort_values('fileSetName')   # exposures, not visit or mosaic products
    T.to_csv(f'{W}/obs_1054_plan{p}_all.csv', index=False); print(f'plan {p}: {len(T)} exposures x detectors', T.optical_element.value_counts().to_dict(), flush=True)
