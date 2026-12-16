# Compare the aperture census (54) with the old PSF-total census (19/20): overlap, sign balance,
# blend dependence, recovery of candidates 2/3/5, known events, and the 421-star tight list.
import numpy as np, pandas as pd, glob
from scipy.spatial import cKDTree
B = '/home/jovyan/work/roman_gc'
xy = lambda ra, dec: np.c_[np.asarray(ra) * np.cos(np.radians(-29)) * 3600, np.asarray(dec) * 3600]
A = pd.read_parquet(f'{B}/lc/aper_census.parquet'); O = pd.read_parquet(f'{B}/lc/variables_2filt.parquet')
O['dm'] = O[['dm_F062', 'dm_F184', 'dm_F213']].median(axis=1)
d, i = cKDTree(xy(O.ra, O.dec)).query(xy(A.ra, A.dec), distance_upper_bound=0.15)
A['old'] = d < 0.15
d2, _ = cKDTree(xy(A.ra, A.dec)).query(xy(O.ra, O.dec), distance_upper_bound=0.15)
print(f'aper {len(A)} (fades {(A.dm>0).mean():.2f}); old {len(O)} (fades {(O.dm>0).mean():.2f})')
print(f'aper also in old: {A.old.sum()} ({A.old.mean():.2f}); old kept by aper: {(d2<0.15).sum()} ({(d2<0.15).mean():.2f})')
for nm, X in [('aper', A), ('old', O)]:
    X = X.copy(); X['amp'] = pd.cut(X.dm.abs(), [0, .05, .1, .2, .5, 1, 9])
    print(nm, X.groupby('amp', observed=True).dm.agg(n='size', fade_frac=lambda v: (v > 0).mean()).round(2).to_dict('index'))
# blend dependence: use old per-anchor blend (magg5 vs m5) for every 3rd anchor, match to new per-anchor rows
rows = []
for f in sorted(glob.glob(f'{B}/lc_out/*.parquet'))[::6]:
    n = f.replace('lc_out', 'lc_aper_out')
    try: N = pd.read_parquet(n)
    except Exception: continue
    Ol = pd.read_parquet(f, columns=['ra', 'dec', 'm5', 'magg5'])
    dd, ii = cKDTree(xy(Ol.ra, Ol.dec)).query(xy(N.ra, N.dec), distance_upper_bound=0.05)
    N = N[dd < 0.05].copy(); N['blend'] = 1 - 10 ** (-0.4 * (Ol.m5.values[ii[dd < 0.05]] - Ol.magg5.values[ii[dd < 0.05]]))
    N['filt'] = f.split('/')[-1][:4]
    rows.append(N[(N.n3 >= 2) & (N.fl == 0) & (N.e5 < 0.1) & (N.m5 > 14) & (N.m5 < 21)])
D = pd.concat(rows); D['bb'] = pd.cut(D.blend, [-1, 0.01, 0.2, 0.5, 1.01], labels=['none', '<0.2', '0.2-0.5', '>0.5'])
S = D[D.z.abs() >= 5]
print('aper per-filter significant fade fraction by plan-5 blend:')
print(S.groupby(['filt', 'bb'], observed=True).z.agg(n='size', fade_frac=lambda v: (v > 0).mean()).round(2))
print('significant fraction by blend:', (D.z.abs() >= 5).groupby(D.bb, observed=True).mean().round(4).to_dict())
# candidates and known events
C = pd.DataFrame({'name': ['cand2', 'cand3', 'cand5'], 'ra': [265.60401, 267.65977, 268.68558], 'dec': [-28.25924, -30.27733, -29.54384]})
d, i = cKDTree(xy(A.ra, A.dec)).query(xy(C.ra, C.dec))
for k, r in C.iterrows(): print(r['name'], f'sep {d[k]:.2f}"', A.iloc[i[k]][['nf', 'dm', 'm5']].round(3).to_dict())
T = pd.read_csv(f'{B}/lc/ml_candidates.csv')
d, _ = cKDTree(xy(A.ra, A.dec)).query(xy(T.ra, T.dec))
T['kept'] = d < 0.15
T['sign'] = np.where(T.dm_mean > 0, 'fade', 'bright')
print('tight 421 kept by aper census:', T.groupby('sign').kept.agg(['size', 'sum']).to_dict('index'))
G = pd.read_csv(f'{B}/lc/ml_gold.csv'); d, _ = cKDTree(xy(A.ra, A.dec)).query(xy(G.ra, G.dec))
print('gold 14 kept:', int((d < 0.15).sum()), np.round(d, 2).tolist())
K = pd.read_csv(f'{B}/lc/known_events_measured.csv')
for ev in ['KMT-2026-BLG-2105', 'KMT-2026-BLG-1867']:
    r = K[K.ev == ev].iloc[0]; dd, ii = cKDTree(xy(A.ra, A.dec)).query(xy([r.ra], [r.dec]))
    print(ev, f'nearest aper variable {dd[0]:.2f}"', A.iloc[ii[0]][['nf', 'dm']].round(3).to_dict())
A.to_parquet(f'{B}/lc/aper_census.parquet')
