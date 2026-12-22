"""Rerun the raw-data steps for one star's field and compare with the stored tables (a few GB of downloads instead of
hundreds). Steps: 54 (0.2" aperture changes, F213 and F184 anchors), then 61 and 62 (image photometry of the star).
Needs the exposure lists of 75. Usage: python analysis/79_check_subset.py census|photometry [tid, default 3006]
"""
import os, subprocess, sys, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from rpaths import W, src, load
mode = sys.argv[1]; tid = int(sys.argv[2]) if len(sys.argv) > 2 else 3006
S = pd.read_csv('data/shortlist.csv').set_index('tid').loc[tid]
if mode == 'census':
    from concurrent.futures import ThreadPoolExecutor
    A = load('54_aper_lightcurves.py'); pool = pd.read_parquet('data/selection_inputs/pool_vvv.parquet')
    for f in ('F213', 'F184'):
        a5, P5, PA5 = A.fp(5); a3, P3, PA3 = A.fp(3)
        i5 = next(i for i in a5.index[a5.optical_element == f] if A.full_inside(PA5[i], np.array([S.ra]), np.array([S.dec]), 2.0)[0])
        c3 = [j for j in a3.index[a3.optical_element == f] if PA3[j].intersects_path(PA5[i5])]
        with ThreadPoolExecutor(6) as ex: list(ex.map(A.slim, [a5.fileSetName[i5]] + list(a3.fileSetName[c3])))
        print(f, a5.fileSetName[i5], A.anchor(i5, f), flush=True)
        X = pd.read_parquet(f'{A.TO}/{f}_{i5:05d}.parquet'); xy = lambda t: np.c_[t.ra * np.cos(np.radians(-29)) * 3600, t.dec * 3600]
        d, k = cKDTree(xy(X)).query(xy(pool)); m = d < .001; c = 'dm213' if f == 'F213' else 'dm184'; q = pool[m]; e = abs(X.dm.values[k[m]] - q[c].values); s = cKDTree(xy(X)).query([[S.ra * np.cos(np.radians(-29)) * 3600, S.dec * 3600]])[1][0]
        print(f'  pool stars in this catalog {m.sum()}: median |difference| {np.median(e):.2g} mag, max {e.max():.2g}, identical within 1e-4: {(e < 1e-4).mean():.3f}; tid {tid}: dm {X.dm.values[s]:+.4f}')
else:
    T = pd.DataFrame([dict(ra=S.ra, dec=S.dec, m213=S.m213, tid=0, grp='pool')]); T.to_csv(f'{W}/lc/vet_targets.csv', index=False)
    for p, m in ((3, '1'), (4, '1'), (5, '0')): subprocess.run([sys.executable, src('61_batch_forced.py'), '4'], check=True, env={**os.environ, 'ONLY_PLAN': str(p), 'MASK_AP': m})
    subprocess.run([sys.executable, src('62_batch_eval.py')], check=True)
    R = pd.read_parquet(f'{W}/lc/vet62_exposures.parquet')[['fs', 'plan', 'filt', 'dm', 'err']]; O = pd.read_csv('rnaas/roman_photometry.csv')
    M = R.merge(O, left_on='fs', right_on='exposure', how='left'); M['diff'] = M.dm - M.dmag; print(M[['fs', 'filt', 'dm', 'err', 'dmag', 'dmag_err', 'diff']].round(4).to_string())
