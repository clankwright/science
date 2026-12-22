# Persistence (detector afterglow) test for the aperture census (54).
# For every measurement of a target star in a plan 3 (Oct 7) or plan 5 (Oct 19) exposure, find the
# brightest source that sat within R px of the same detector pixel in any exposure on that
# detector in the preceding DT hours. Persistence adds flux, so it would make plan 3 too bright
# (fake fade) or plan 5 too bright (fake brightening). Compare significant fades, brightenings
# and non-variable controls. Brightness = aper16 (1.6") flux, which stays large for saturated stars.
import os, glob, time, numpy as np, pandas as pd, s3fs, pyarrow.parquet as pq
from scipy.spatial import cKDTree
from concurrent.futures import ThreadPoolExecutor
from rpaths import W as B, SCRATCH; ZP = 31.4; R = 4.0; DT = 3.0
SL = f'{SCRATCH}/lc_cats_xy'; os.makedirs(SL, exist_ok=True)
fs = s3fs.S3FileSystem(anon=True, default_cache_type='none')
FILTS = ('F062', 'F184', 'F213')
O = pd.concat([pd.read_csv(f'{B}/obs_1054_plan{p}_all.csv') for p in (3, 5)])
O = O[O.ma_table_name.str.startswith('IM')].copy()
O['t'] = (pd.to_datetime(O.exposure_start_time, format='ISO8601') - pd.Timestamp('2026-10-01')).dt.total_seconds() / 3600   # hours
O = O.sort_values('t').reset_index(drop=True)

def slim(fset):
    p = f'{SL}/{fset}.parquet'
    if os.path.exists(p): return True
    try:
        with fs.open(f'stpubdata/roman/public/1054/L4/{fset}_cat.parquet') as fh:
            T = pq.ParquetFile(fh).read(columns=['ra', 'dec', 'x_psf', 'y_psf', 'x_centroid', 'y_centroid', 'aper16_flux']).to_pandas()
    except FileNotFoundError:
        return False
    x = np.where(np.isfinite(T.x_psf), T.x_psf, T.x_centroid); y = np.where(np.isfinite(T.y_psf), T.y_psf, T.y_centroid)
    m16 = ZP - 2.5 * np.log10(np.clip(T.aper16_flux.values, 1e-3, None))
    pd.DataFrame({'ra': T.ra.values, 'dec': T.dec.values, 'x': x.astype('f4'), 'y': y.astype('f4'),
                  'm16': m16.astype('f4')}).to_parquet(p, index=False)
    return True

t0 = time.time()
with ThreadPoolExecutor(8) as ex: ok = list(ex.map(slim, O.fileSetName))
O = O[ok].reset_index(drop=True)
print('slimmed', len(O), round(time.time() - t0), 's', flush=True)

# targets: significant rows (|z| >= 5) and controls (|z| < 2), per filter, same cuts as the census
rng = np.random.default_rng(1)
TG = {}
for f in FILTS:
    rows = []
    for p in sorted(glob.glob(f'{B}/lc_aper_out/{f}_*.parquet')):
        X = pd.read_parquet(p); X = X[(X.n3 >= 2) & (X.fl == 0) & (X.e5 < 0.1) & (X.m5 > 14) & (X.m5 < 21) & (X.zs < 3)]
        sig = X[X.z.abs() >= 5]; ctl = X[X.z.abs() < 2]
        ctl = ctl.iloc[rng.choice(len(ctl), min(len(ctl), max(len(sig), 1)), replace=False)]
        rows.append(pd.concat([sig.assign(kind=np.where(sig.z > 0, 'fade', 'bright')), ctl.assign(kind='control')]))
    T = pd.concat(rows).drop_duplicates(['ra', 'dec']).reset_index(drop=True)
    T['p3'] = 99.0; T['p5'] = 99.0     # brightest prior source on the same pixels (mag), plan 3 / plan 5
    TG[f] = T; print(f, T.kind.value_counts().to_dict(), flush=True)

def sky(ra, dec): return np.c_[np.asarray(ra) * np.cos(np.radians(-29)) * 3600, np.asarray(dec) * 3600]
TREE = {f: cKDTree(sky(TG[f].ra, TG[f].dec)) for f in FILTS}
BRIGHT = {}
def bright(fset):
    if fset not in BRIGHT:
        C = pd.read_parquet(f'{SL}/{fset}.parquet'); C = C[C.m16 < 17]
        BRIGHT[fset] = (cKDTree(np.c_[C.x, C.y]) if len(C) else None, C.m16.values)
    return BRIGHT[fset]

for det, G in O.groupby('detector'):
    G = G.sort_values('t'); BRIGHT.clear()
    for _, e in G.iterrows():
        f = e.optical_element
        if f not in FILTS: continue
        C = pd.read_parquet(f'{SL}/{e.fileSetName}.parquet')
        tr = cKDTree(sky(C.ra, C.dec))
        # match targets to this exposure's sources within 0.1"
        T = TG[f]; d, i = tr.query(sky(T.ra, T.dec), distance_upper_bound=0.1)
        hit = np.where(d < 0.1)[0]
        if not len(hit): continue
        xy = np.c_[C.x.values[i[hit]], C.y.values[i[hit]]]
        best = np.full(len(hit), 99.0)
        prior = G[(G.t < e.t) & (G.t >= e.t - DT)]
        for fs_p in prior.fileSetName:
            btr, bm = bright(fs_p)
            if btr is None: continue
            L = btr.query_ball_point(xy, R)
            for k, l in enumerate(L):
                if l: best[k] = min(best[k], bm[l].min())
        col = 'p3' if e.execution_plan == 3 else 'p5'
        T.loc[hit, col] = np.minimum(T.loc[hit, col].values, best)
    print(det, round(time.time() - t0), 's', flush=True)

pd.set_option('display.width', 200)
A = pd.concat([TG[f].assign(filt=f) for f in FILTS]); A.to_parquet(f'{B}/lc/persistence_targets.parquet')
for col in ('p3', 'p5'):
    A['b'] = pd.cut(A[col], [-99, 12, 14, 16, 17, 100], labels=['<12', '12-14', '14-16', '16-17', 'none'])
    print(f'\n== {col}: brightest source on the same pixels in the preceding {DT} h (aper16 mag)')
    print(pd.crosstab([A.filt, A.b], A.kind, normalize='columns').round(4))
    S = A[A.kind != 'control']
    print('fade fraction of significant rows by', col); print(S.groupby(['filt', 'b'], observed=True).kind.agg(n='size', fade_frac=lambda v: (v == 'fade').mean()).round(3))
