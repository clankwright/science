"""Control lists for the relaxed selection (54, 58-60, 76), made with the same code and cuts as the real list.
  real    Oct 19-20 against Oct 7 (check: must reproduce the stored pool)
  split   Oct 7 against itself: first dither against the other two (a star can have at most 2 earlier exposures instead of 3)
  inv     Oct 19-20 against Oct 7, F184 change required to have the OPPOSITE sign and the same size
  scr     as real, but every star's F184 measurement is taken from another star within 0.5 mag on the same detector (10 draws)
Stages: tables K_FROM K_TO (54's per-anchor tables, needs 82) | select | virac | targets
Output: $ROMAN_GC_WORK/null_{real,split}/, out/checks/null_{pool,targets,counts}.csv
"""
import glob, os, sys, time, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from matplotlib.path import Path
from rpaths import W, load
O = 'out/checks'; NS = 10
def xy(T): return np.c_[T.ra * np.cos(np.radians(-29.0)) * 3600, T.dec * 3600]
def setup(kind):
    A = load('54_aper_lightcurves.py'); A.TO = f'{W}/null_{kind}'; os.makedirs(A.TO, exist_ok=True); A.FP.clear()
    if kind == 'split':
        a, P, PA = A.ka.load_footprints(3)[0], None, None; a, polys = A.ka.load_footprints(3); d = a.fileSetName.str.split('_').str[1]
        for p, k in ((5, d == '0001'), (3, d != '0001')): i = np.where(k)[0]; q = [polys[j] for j in i]; A.FP[p] = (a.iloc[i].reset_index(drop=True), q, [Path(v) for v in q])
    return A
def job(a):
    kind, f, i = a
    if kind != job.kind: job.A = setup(kind); job.kind = kind
    return job.A.anchor(i, f)
job.kind = None
def tables(k0, k1):
    import multiprocessing as mp
    S = load('82_null_catalogs.py').sample(28); R = setup('real'); have = lambda fs: os.path.exists(f'{R.SL}/{fs}.parquet'); jobs = []
    for s in S[k0:k1]:
        for f in ('F213', 'F184'): jobs += [('real', f, i) for i in s[f]]
    c = np.array([p.mean(0) for p in R.fp(5)[1]]); U = setup('split'); a, P, _ = U.fp(5); n = np.array([p.mean(0) for p in P])
    for f in ('F213', 'F184'):                                 # first-dither Oct 7 detectors nearest the sampled Oct 19 ones
        j = np.where(a.optical_element == f)[0]; ce = c[[i for s in S[k0:k1] for i in s['F213']]]; al = c[[i for s in S for i in s['F213']]]; own = np.concatenate([[q] * len(s['F213']) for q, s in enumerate(S)])
        w = cKDTree(al).query(n[j])[1]; jobs += [('split', f, int(i)) for i, z in zip(j, own[w]) if k0 <= z < k1]
    t0 = time.time()
    with mp.get_context('fork').Pool(int(os.environ.get('NP', 3))) as p: r = p.map(job, jobs, chunksize=6)
    print(k0, k1, len(jobs), 'anchors', pd.Series([x if x in ('done', 'nocat') else 'made' for x in r]).value_counts().to_dict(), round(time.time() - t0), 's', flush=True)
def cut(X): return X[(X.e5 < 0.1) & ((X.fl & ~1) == 0) & (X.z.abs() >= 5) & (X.dm.abs() >= 0.15) & ((X.n3 == 1) | (X.zs < 3))]
def pair(A, B, inv=False):
    A, B = A.drop_duplicates(['ra', 'dec']), B.drop_duplicates(['ra', 'dec']); d, j = cKDTree(xy(B)).query(xy(A), distance_upper_bound=0.1); ok = np.isfinite(d); A = A[ok].reset_index(drop=True); B = B.iloc[j[ok]].reset_index(drop=True); s = -1 if inv else 1
    M = pd.DataFrame(dict(ra=A.ra, dec=A.dec, m213=A.m5, dm213=A.dm, dm184=B.dm, n3=np.minimum(A.n3, B.n3), fl=A.fl | B.fl, e=np.hypot(A.e5, B.e5))); n0 = len(M)
    M = M[np.sign(M.dm213) == s * np.sign(M.dm184)]; n1 = len(M); M['ddm'] = s * M.dm184 - M.dm213
    M = M[(M.ddm.abs() < 0.05 + 3 * M.e) & (M.dm213.abs() >= 0.2)]; return M, n0, n1
def select():
    T = {(k, f): [] for k in ('real', 'split') for f in ('F213', 'F184')}; SC = [[] for _ in range(NS)]; rng = np.random.default_rng(2); cnt = []; na = {}; ns = {}
    for (k, f) in T:
        fl = sorted(glob.glob(f'{W}/null_{k}/{f}_*.parquet')); na[k, f] = len(fl); tot = 0
        for p in fl:
            X = pd.read_parquet(p); tot += len(X); T[k, f].append(cut(X))
            if (k, f) == ('real', 'F184'):
                b = np.floor(X.m5.values * 2); o = np.argsort(b, kind='stable'); bb = b[o]; e = np.r_[0, np.where(np.diff(bb))[0] + 1, len(bb)]; V = X[['e5', 'n3', 'fl', 'dm', 'z', 'zs']]
                for q in range(NS):
                    pm = o.copy()
                    for u, v in zip(e[:-1], e[1:]): pm[u:v] = rng.permutation(pm[u:v])
                    src = np.empty(len(X), int); src[o] = pm; Y = V.iloc[src].reset_index(drop=True); Y.insert(0, 'ra', X.ra.values); Y.insert(1, 'dec', X.dec.values); SC[q].append(cut(Y))
        ns[k, f] = tot; T[k, f] = pd.concat(T[k, f]); print(k, f, 'detectors', na[k, f], 'stars', tot, 'significant', len(T[k, f]), flush=True)
    P = []
    for k, L, inv in [('real', [(T['real', 'F213'], T['real', 'F184'])], 0), ('split', [(T['split', 'F213'], T['split', 'F184'])], 0), ('inv', [(T['real', 'F213'], T['real', 'F184'])], 1), ('scr', [(T['real', 'F213'], pd.concat(s)) for s in SC], 0)]:
        for q, (a, b) in enumerate(L):
            M, n0, n1 = pair(a, b, inv); P.append(M.assign(kind=k, draw=q)); cnt.append(dict(kind=k, draw=q, matched=n0, sign=n1, pool=len(M)))
    P = pd.concat(P, ignore_index=True); P.to_csv(f'{O}/null_pool.csv', index=False); C = pd.DataFrame(cnt); C.to_csv(f'{O}/null_counts.csv', index=False); print(C.groupby('kind', sort=False)[['matched', 'sign', 'pool']].mean())
    Q = pd.read_csv('out/relaxed/relaxed_pool_02.csv'); r = P[P.kind == 'real']; d, _ = cKDTree(xy(Q)).query(xy(r)); g, _ = cKDTree(xy(r)).query(xy(Q)); print('real pool here', len(r), 'found in the stored pool', (d < .01).sum(), '; stored pool', len(Q), 'found here', (g < .01).sum())
def virac():
    import pyvo; from concurrent.futures import ThreadPoolExecutor
    P = pd.read_csv(f'{O}/null_pool.csv'); P = P[P.kind != 'real'].drop_duplicates(['ra', 'dec']); s = pyvo.dal.TAPService('https://archive.eso.org/tap_cat'); os.makedirs(f'{O}/virac', exist_ok=True)
    def q(i):
        X = P.iloc[i:i + 200]; p = f'{O}/virac/{len(P)}_{i:05d}.csv'
        if os.path.exists(p): return
        w = ' or '.join(f"1=contains(point('',ra,de),circle('',{r:.6f},{d:.6f},0.0001389))" for r, d in zip(X.ra, X.dec))
        for k in range(4):
            try: s.run_sync(f'select sourceid, ra, de, phot_ks_mean_mag, phot_ks_std_mag, ks_n_det from safcat.VVVX_VIRAC_V2_SOURCES where {w}').to_table().to_pandas().to_csv(p + '.tmp', index=False); os.replace(p + '.tmp', p); return
            except Exception as e: print(i, 'retry', str(e)[:80], flush=True); time.sleep(8)
    with ThreadPoolExecutor(4) as ex: list(ex.map(q, range(0, len(P), 200)))
    V = pd.concat([pd.read_csv(p) for p in glob.glob(f'{O}/virac/{len(P)}_*.csv')]).drop_duplicates('sourceid'); V.to_csv(f'{O}/null_virac.csv', index=False); print('null stars', len(P), 'VIRAC2 sources', len(V))
def targets():
    P = pd.read_csv(f'{O}/null_pool.csv'); V = pd.concat([pd.read_csv(f'{O}/null_virac.csv'), pd.read_csv('out/relaxed/virac_pool.csv')]).drop_duplicates('sourceid').reset_index(drop=True)
    F = pd.read_csv('out/relaxed/virac_field.csv'); F = F[(F.ks_n_det > 50) & F.phot_ks_std_mag.notna()]; bins = np.arange(10, 18.6, .5); F['b'] = np.digitize(F.phot_ks_mean_mag, bins); G = {b: np.sort(g.phot_ks_std_mag.values) for b, g in F.groupby('b')}
    d, j = cKDTree(xy(V.rename(columns=dict(de='dec')))).query(xy(P)); v = V.iloc[j].reset_index(drop=True); hit = d <= .5; P['v_sourceid'] = np.where(hit, v.sourceid, 0).astype('int64'); ks, sd, nd = (np.where(hit, v[c], np.nan) for c in ('phot_ks_mean_mag', 'phot_ks_std_mag', 'ks_n_det'))
    P['vpct'] = [np.nan if not np.isfinite(k) or n < 50 or len(G.get(np.digitize(k, bins), [])) <= 30 else np.searchsorted(G[np.digitize(k, bins)], s) / len(G[np.digitize(k, bins)]) * 100 for k, s, n in zip(ks, sd, nd)]
    big = P.dm213.abs() >= .3; near = abs(P.m213 - ks - 1.85) < .5; P['amp'] = big; P['target'] = big & (~hit | (((P.vpct < 70) | (nd < 50)) & near)); T = P[P.target].copy(); T.to_csv(f'{O}/null_targets.csv', index=False)
    print(P.groupby(['kind', 'draw'], sort=False)[['amp', 'target']].sum().groupby('kind', sort=False).mean()); R = pd.read_csv('out/relaxed/vet_targets.csv'); r = T[T.kind == 'real']; print('real targets', len(r), 'also in the stored list', (cKDTree(xy(R)).query(xy(r))[0] < .01).sum(), 'of', (R.grp == 'pool').sum())
if __name__ == '__main__':
    {'tables': lambda: tables(int(sys.argv[2]), int(sys.argv[3])), 'select': select, 'virac': virac, 'targets': targets}[sys.argv[1]]()
