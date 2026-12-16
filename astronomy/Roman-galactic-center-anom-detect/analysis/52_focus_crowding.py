# Does the Oct 7 -> Oct 19 change (plan 5 minus plan 3, lc_out) depend on neighbor light?
# Focus changed Oct 8 and Oct 12 (STScI commissioning-data considerations). A PSF change would
# bias crowded stars, more in F062 than F213. Uses every 3rd anchor.
import glob, numpy as np, pandas as pd
from scipy.spatial import cKDTree
B = '/home/jovyan/work/roman_gc'
rows = []
for f in sorted(glob.glob(B + '/lc_out/*.parquet'))[::3]:
    filt = f.split('/')[-1][:4]
    T = pd.read_parquet(f)
    d0 = np.deg2rad(T.dec.median())
    x = (T.ra.values - T.ra.median()) * np.cos(d0) * 3600; y = (T.dec.values - T.dec.median()) * 3600
    fl = 10 ** (-0.4 * T.m5.values)
    tr = cKDTree(np.c_[x, y])
    L15 = tr.query_ball_point(np.c_[x, y], 1.5)
    nb = np.array([fl[l].sum() for l in L15]) - 10 ** (-0.4 * T.magg5.values)   # 0.5-1.5" ring (approx)
    T['ring'] = np.clip(nb, 0, None) / fl
    T['blend'] = 1 - 10 ** (-0.4 * (T.m5 - T.magg5))
    T['filt'] = filt
    rows.append(T[(T.n3 >= 2) & (T.fl == 0) & (T.e5 < 0.1) & (T.m5 > 14) & (T.m5 < 21)])
D = pd.concat(rows); D.to_parquet(B + '/lc/focus_crowding_sample.parquet')
print('stars', len(D))
D['mb'] = pd.cut(D.m5, [14, 17, 19, 21])
D['rb'] = pd.cut(D.ring, [-1, 0.1, 0.5, 2, 10, 1e9], labels=['<0.1', '0.1-0.5', '0.5-2', '2-10', '>10'])
D['bb'] = pd.cut(D.blend, [-1, 0.01, 0.2, 0.5, 1.01], labels=['none', '<0.2', '0.2-0.5', '>0.5'])
def s(g):
    sg = g[abs(g.z) >= 5]
    return pd.Series({'n': len(g), 'med_dm_mmag': 1000 * g.dm.median(), 'mean_z': g.z.clip(-10, 10).mean(),
                      'n_sig': len(sg), 'fade_frac': (sg.z > 0).mean() if len(sg) else np.nan})
pd.set_option('display.width', 200); pd.set_option('display.max_rows', 200)
for key in ['rb', 'bb']:
    print('\n== by', key); print(D.groupby(['filt', 'mb', key], observed=True).apply(s).round(3))
