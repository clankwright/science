# Fill the detector gaps of the plan 5 (Oct 19-20) star sample with plan 3 (Oct 7) stars, for viz/color_depth.
# Gap = 8" sky cell with <= 2 plan 5 stars (mean about 9). Plan 3 stars in gap cells are de-duplicated across
# overlapping exposures (0.1"), matched F184-F213 (0.1"), and sampled at the same rate as the plan 5 sample.
# Run on the Nexus: python 37_fill_gaps.py -> roman_gc/cdepth/stars_filled.json
import os, sys, glob, json, base64, time
os.chdir('/home/jovyan/work/roman_gc'); sys.argv = ['x']
exec(open('_19.py').read())
from concurrent.futures import ThreadPoolExecutor
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
O = f'{W}/cdepth'
Rg = np.array([[-0.0548755604162154, -0.8734370902348850, -0.4838350155487132],
               [0.4941094278755837, -0.4448296299600112, 0.7469822444972189],
               [-0.8676661490190047, -0.1980763734312015, 0.4559837761750669]])
def lb(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    g = Rg @ np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
    l = np.degrees(np.arctan2(g[1], g[0])); return np.where(l > 180, l - 360, l), np.degrees(np.arcsin(g[2]))
CELL = 8 / 3600
DEDUP = 0.25    # arcsec: plan 3 repeats of one star across exposures differ by more than 0.1"
a = fp(3)[0]; a = a[a.optical_element.isin(['F184', 'F213'])]
t0 = time.time()
with ThreadPoolExecutor(16) as ex: ok = list(ex.map(slim, a.fileSetName))   # cached in /tmp/lc_cats after the first run
print('plan 3 catalogs', sum(ok), '/', len(ok), f'{time.time() - t0:.0f}s', flush=True)
# plan 5 coverage
P5 = pd.concat([pd.read_parquet(p, columns=['ra', 'dec']) for p in glob.glob(f'{W}/lc_out/F213_*.parquet')])
l5, b5 = lb(P5.ra.values, P5.dec.values)
L0, B0 = -1.4, -2.1
key = lambda l, b: np.floor((l - L0) / CELL).astype(np.int64) * 100000 + np.floor((b - B0) / CELL).astype(np.int64)
ck, cn = np.unique(key(l5, b5), return_counts=True); dense = set(ck[cn > 2].tolist())
print('plan 5 cells', len(ck), 'dense', len(dense), flush=True)
def gather(filt):
    out = []
    for f in a.fileSetName[a.optical_element == filt]:
        T = load(f)
        if T is None: continue
        T = T[T.e < 0.05]; l, b = lb(T.ra.values, T.dec.values)
        m = np.array([x not in dense for x in key(l, b).tolist()])
        out.append(pd.DataFrame({'l': l[m], 'b': b[m], 'm': T.m.values[m]}))
    S = pd.concat(out, ignore_index=True)
    P = cKDTree(np.column_stack([S.l, S.b]) * 3600).query_pairs(DEDUP, output_type='ndarray')
    n = len(S); _, lab = connected_components(coo_matrix((np.ones(len(P), bool), (P[:, 0], P[:, 1])), shape=(n, n)), directed=False)
    S['lab'] = lab; S = S.groupby('lab').agg(l=('l', 'mean'), b=('b', 'mean'), m=('m', 'median')).reset_index(drop=True)
    print(filt, 'gap stars', len(S), flush=True); return S
H = gather('F184'); K = gather('F213')
d, i = cKDTree(np.column_stack([H.l, H.b]) * 3600).query(np.column_stack([K.l, K.b]) * 3600, distance_upper_bound=0.1)
ok = np.isfinite(d); l, b, k, c = K.l.values[ok], K.b.values[ok], K.m.values[ok], H.m.values[i[ok]] - K.m.values[ok]
rate = 450000 / 18600612
s = np.random.default_rng(2).random(len(l)) < rate
gcells = len(np.unique(key(l, b)))
print('gap stars matched', ok.sum(), 'sampled', s.sum(), 'per cell', round(ok.sum() / gcells, 2), 'plan 5 per dense cell', round(18600612 / len(dense), 2), flush=True)
q5 = np.frombuffer(base64.b64decode(json.load(open(f'{O}/stars.json'))['q']), '<i2').reshape(-1, 4)
q3 = np.column_stack([l[s] * 1e4, b[s] * 1e4, k[s] * 1000, np.clip(c[s], -3, 3) * 1e4]).round().astype('<i2')
q = np.vstack([q5, q3])
json.dump({'n': len(q), 'n3': int(len(q3)), 'q': base64.b64encode(q.tobytes()).decode()}, open(f'{O}/stars_filled.json', 'w'))
print('done', len(q), flush=True)
