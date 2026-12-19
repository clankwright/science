# Apply VVV VIRAC2 quietness (2010-2019 Ks scatter vs field stars of the same Ks) to the relaxed achromatic pool.
import pandas as pd, numpy as np, pyvo, os
from scipy.spatial import cKDTree
M = pd.read_csv('out/relaxed/relaxed_pool_02.csv'); V = pd.read_csv('out/relaxed/virac_pool.csv')
S = pd.read_csv('/tmp/claude-1000/s/706798056510/scratchpad/skydex/sky.csv')
S = pd.concat([S, pd.DataFrame(dict(internal_id=['cand2', 'cand3', 'cand5'], set='ours', ra_deg=[265.60401, 267.65977, 268.68558], dec_deg=[-28.25924, -30.27733, -29.54384]))], ignore_index=True)
xy = lambda r, d: np.c_[r * np.cos(np.radians(-29)) * 3600, d * 3600]
d, j = cKDTree(xy(V.ra, V.de)).query(xy(M.ra, M.dec))
M = M.join(V.iloc[j].reset_index(drop=True).add_prefix('v_')); M['vsep'] = d
M.loc[M.vsep > 0.5, [c for c in M if c.startswith('v_')]] = np.nan
# field reference: all VIRAC2 sources in 3 small circles
R = 'out/relaxed/virac_field.csv'
if not os.path.exists(R):
    s = pyvo.dal.TAPService('https://archive.eso.org/tap_cat')
    parts = [s.run_sync(f"select phot_ks_mean_mag, phot_ks_std_mag, ks_n_det from safcat.VVVX_VIRAC_V2_SOURCES where 1=contains(point('',ra,de),circle('',{r},{dd},0.03))").to_table().to_pandas()
             for r, dd in [(266.4, -28.9), (267.2, -29.6), (265.9, -29.4)]]
    pd.concat(parts).to_csv(R, index=False)
F = pd.read_csv(R); F = F[(F.ks_n_det > 50) & F.phot_ks_std_mag.notna()]
bins = np.arange(10, 18.6, 0.5)
F['b'] = np.digitize(F.phot_ks_mean_mag, bins)
def pct(row):
    if not np.isfinite(row.v_phot_ks_mean_mag) or row.v_ks_n_det < 50: return np.nan
    g = F[F.b == np.digitize(row.v_phot_ks_mean_mag, bins)].phot_ks_std_mag
    return (g < row.v_phot_ks_std_mag).mean() * 100 if len(g) > 30 else np.nan
M['vpct'] = M.apply(pct, axis=1)
print('field ref stars', len(F))
d, j = cKDTree(xy(M.ra, M.dec)).query(xy(S.ra_deg, S.dec_deg))
K = M.iloc[j].reset_index(drop=True); K['id'] = S.internal_id; K['set'] = S.set; K['sep'] = d
print(K[d < 0.3][['id', 'set', 'dm213', 'v_phot_ks_mean_mag', 'v_phot_ks_std_mag', 'v_ks_n_det', 'vsep', 'vpct']].round(3).to_string())
M.to_csv('out/relaxed/pool_vvv.csv', index=False)
ok = M.n3 >= 1
for lab, k in [('no VIRAC2 match', M.v_sourceid.isna()), ('VIRAC2 < 50 det', M.v_ks_n_det < 50)]:
    print(lab, k.sum())
for p in [30, 50, 70, 80]:
    for amin in [0.2, 0.3]:
        k = (M.vpct < p) & (M.dm213.abs() >= amin)
        print(f'quiet pct<{p}, |dm|>={amin}: {k.sum()} (brighten {(k & (M.dm213 < 0)).sum()}, n3>=2 {(k & (M.n3 >= 2)).sum()}, n3>=2 & fl==0 {(k & (M.n3 >= 2) & (M.fl == 0)).sum()})')
