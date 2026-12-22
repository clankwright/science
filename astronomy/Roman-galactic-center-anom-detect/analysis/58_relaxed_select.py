# Relaxed achromatic selection on the 0.2" aperture tables (lc_aper_out), F184 + F213 only:
# allow psf flag bit 1 (partial fit box), allow a single Oct 7 exposure, no F062 requirement.
# Reports the candidate pool and recovery of the Skydex stars (Zenodo 10.5281/zenodo.25146629) and our 3.
import glob, numpy as np, pandas as pd
from scipy.spatial import cKDTree
W = '/home/jovyan/work/roman_gc'
S = pd.read_csv(f'{W}/lc/skydex.csv')
ours = pd.DataFrame(dict(internal_id=['cand2', 'cand3', 'cand5'], set='ours',
                         ra_deg=[265.60401, 267.65977, 268.68558], dec_deg=[-28.25924, -30.27733, -29.54384]))
S = pd.concat([S, ours], ignore_index=True)
def xy(ra, dec): return np.c_[ra * np.cos(np.radians(-29.0)) * 3600, dec * 3600]
T = {}
for f in ['F184', 'F213', 'F062']:
    rows = []
    for p in sorted(glob.glob(f'{W}/lc_aper_out/{f}_*.parquet')):
        X = pd.read_parquet(p)
        X = X[(X.e5 < 0.1) & ((X.fl & ~1) == 0) & (X.z.abs() >= 5) & (X.dm.abs() >= 0.15) & ((X.n3 == 1) | (X.zs < 3))]
        rows.append(X)
    T[f] = pd.concat(rows).drop_duplicates(subset=['ra', 'dec']).reset_index(drop=True)
    print(f, len(T[f]), flush=True)
A, B = T['F213'], T['F184']
d, j = cKDTree(xy(B.ra, B.dec)).query(xy(A.ra, A.dec), distance_upper_bound=0.1)
ok = np.isfinite(d); A = A[ok].reset_index(drop=True); B = B.iloc[j[ok]].reset_index(drop=True)
# m213 is the plan 5 (Oct 19) magnitude, NOT Oct 7: Oct 7 = m213 - dm213
M = pd.DataFrame(dict(ra=A.ra, dec=A.dec, m213=A.m5, dm213=A.dm, dm184=B.dm, z213=A.z, z184=B.z,
                      n3=np.minimum(A.n3, B.n3), fl=A.fl | B.fl, e=np.hypot(A.e5, B.e5)))
M = M[np.sign(M.dm213) == np.sign(M.dm184)]
M['ddm'] = M.dm184 - M.dm213
C = T['F062']; d, j = cKDTree(xy(C.ra, C.dec)).query(xy(M.ra, M.dec), distance_upper_bound=0.1)
M['dm062'] = np.where(np.isfinite(d), C.dm.values[np.minimum(j, len(C) - 1)], np.nan)
print('F184+F213 same sign, |dm|>=0.15:', len(M))
for tol in [0.03, 0.05, 0.08]:
    for amin in [0.2, 0.3]:
        k = (M.ddm.abs() < tol + 3 * M.e) & (M.dm213.abs() >= amin)
        print(f'achromatic |ddm|<{tol}+3e, |dm|>={amin}: {k.sum()}  (brighten {(k & (M.dm213 < 0)).sum()}, fade {(k & (M.dm213 > 0)).sum()}, n3=1 {(k & (M.n3 == 1)).sum()})')
M.to_parquet(f'{W}/lc/relaxed_pool.parquet')
d, j = cKDTree(xy(M.ra, M.dec)).query(xy(S.ra_deg, S.dec_deg))
S['sep'] = d.round(2); S['ddm'] = M.ddm.values[np.minimum(j, len(M) - 1)].round(3); S['dm213'] = M.dm213.values[np.minimum(j, len(M) - 1)].round(3)
print(S[['internal_id', 'set', 'sep', 'dm213', 'ddm']].to_string())
