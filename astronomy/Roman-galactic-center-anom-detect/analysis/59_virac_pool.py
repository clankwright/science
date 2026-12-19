# VVV VIRAC2 (ESO TAP safcat.VVVX_VIRAC_V2_SOURCES, Ks 2010-2019) within 0.5" of every star in the relaxed
# achromatic pool (out/relaxed/relaxed_pool_02.csv). ESO TAP has no table upload: 200 circles per query, 4 threads.
import pyvo, pandas as pd, numpy as np, os, time
from concurrent.futures import ThreadPoolExecutor
O = 'out/relaxed/virac_pool.csv'
M = pd.read_csv('out/relaxed/relaxed_pool_02.csv')
s = pyvo.dal.TAPService('https://archive.eso.org/tap_cat')
def q(i):
    p = f'out/relaxed/virac_parts/{i:04d}.csv'
    if os.path.exists(p): return
    X = M.iloc[i:i + 200]
    w = ' or '.join(f"1=contains(point('',ra,de),circle('',{r:.6f},{d:.6f},0.0001389))" for r, d in zip(X.ra, X.dec))
    for k in range(4):
        try:
            r = s.run_sync(f"select sourceid, ra, de, phot_ks_mean_mag, phot_ks_std_mag, ks_n_det, ks_n_amb, ks_skew from safcat.VVVX_VIRAC_V2_SOURCES where {w}").to_table().to_pandas()
            r.to_csv(p + '.tmp', index=False); os.replace(p + '.tmp', p); return
        except Exception as e:
            print(i, 'retry', e, flush=True); time.sleep(10)
os.makedirs('out/relaxed/virac_parts', exist_ok=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(q, range(0, len(M), 200)))
import glob
V = pd.concat([pd.read_csv(p) for p in glob.glob('out/relaxed/virac_parts/*.csv')]).drop_duplicates('sourceid')
V.to_csv(O, index=False); print('done', len(V))
