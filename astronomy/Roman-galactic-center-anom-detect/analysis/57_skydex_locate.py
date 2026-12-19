# Locate Skydex stars (Zenodo 10.5281/zenodo.25146629) in our per-star light curve tables
# (lc_out = catalog flux within 0.5", lc_aper_out = 0.2" aperture) and report the census cuts each fails.
import glob, numpy as np, pandas as pd
W = '/home/jovyan/work/roman_gc'
S = pd.read_csv(f'{W}/lc/skydex.csv')
out = []
for d in ['lc_out', 'lc_aper_out']:
    for p in sorted(glob.glob(f'{W}/{d}/*.parquet')):
        f = p.split('/')[-1].split('_')[0]
        X = pd.read_parquet(p)
        r0, r1, d0, d1 = X.ra.min(), X.ra.max(), X.dec.min(), X.dec.max()
        for _, s in S.iterrows():
            if not (r0 - 1e-3 < s.ra_deg < r1 + 1e-3 and d0 - 1e-3 < s.dec_deg < d1 + 1e-3): continue
            sep = 3600 * np.hypot((X.ra - s.ra_deg) * np.cos(np.radians(s.dec_deg)), X.dec - s.dec_deg)
            i = sep.idxmin()
            if sep[i] < 0.5:
                out.append(dict(id=s.internal_id, set=s.set, src=d, filt=f, file=p.split('/')[-1], sep=sep[i], **X.loc[i].drop(['ra', 'dec']).to_dict()))
R = pd.DataFrame(out)
R['cut'] = np.select([R.n3 < 2, R.fl != 0, R.e5 >= 0.1, R.z.abs() < 5, R.zs >= 3], ['n3<2', 'flag', 'e5', '|z|<5', 'zs>=3'], 'pass')
R.to_csv(f'{W}/lc/skydex_located.csv', index=False)
pd.set_option('display.width', 250)
print(R.sort_values(['id', 'src', 'filt', 'sep']).groupby(['id', 'src', 'filt']).head(1)[['id', 'set', 'src', 'filt', 'sep', 'm5', 'e5', 'n3', 'fl', 'dm', 'z', 'zs', 'cut']].round(3).to_string())
missing = set(S.internal_id) - set(R.id); print('not found in any table:', missing)
