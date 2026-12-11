# Star-by-star brightness changes between plan 3 (Oct 7) and plan 5 (Oct 19-20), from the L4
# source catalogs (PSF photometry), in each of F062, F184, F213.
#
# For every plan 5 detector catalog ("anchor"), each star is matched (0.1") to every plan 3
# exposure of the same filter that covers it. Per plan 3 exposure, the magnitude difference
# d = m5 - m3 (total light within RAGG) is corrected by the median d of the 80 nearest well-measured stars of similar
# brightness (removes zero points, flat and crowding trends). Per star:
#   dm  = mean corrected difference (12-day change; negative = brighter on Oct 19)
#   z   = dm / robust scatter of dm among stars of the same magnitude in this anchor
#   zs  = spread of the plan 3 exposures (minutes apart) / their expected scatter
# Changes use the total catalog flux within RAGG of each star in both epochs, because in this
# crowded field the catalog splits blended light differently in each exposure. dmi is the
# single-source change, for reference.
#
# Run on the Nexus: exec(open('19_lightcurves.py').read()); slim_all(); run_all(); combine()
import sys, os, time, glob, json
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from matplotlib.path import Path
import known_asteroids as ka

W = '/home/jovyan/work/roman_gc'
SL = '/tmp/lc_cats'          # slim per-exposure catalogs (server scratch disk)
TO = '/home/jovyan/work/roman_gc/lc_out'   # per-anchor star tables (persistent: survives a server crash)
OUT = f'{W}/lc'              # persistent results
for d in (SL, TO, OUT): os.makedirs(d, exist_ok=True)
ZP = 31.4                    # psf_flux is in nJy
COLS = ['ra', 'dec', 'psf_flux', 'psf_flux_err', 'psf_flags']
MATCH = 0.1                  # arcsec, same star in two exposures
GONE = 0.3                   # arcsec, nothing at all within this = absent
FILTS = ('F062', 'F184', 'F213')
MBIN = 0.5
RAGG = 0.5                   # arcsec, radius for total-light comparison
FAINT = 22.0                 # floor for an empty circle

FP = {}


def fp(p):
    if p not in FP:
        a, polys = ka.load_footprints(p)
        FP[p] = (a, polys, [Path(q) for q in polys])
    return FP[p]


_FS = None


def _fs():
    global _FS
    if _FS is None:
        import s3fs
        _FS = s3fs.S3FileSystem(anon=True)
    return _FS


def slim(fset):
    p = f'{SL}/{fset}.parquet'
    if os.path.exists(p): return True
    import pyarrow.parquet as pq
    for k in range(4):
        try:
            T = pq.ParquetFile(_fs().open(f'stpubdata/roman/public/1054/L4/{fset}_cat.parquet')).read(columns=COLS).to_pandas()
            T = T[(T.psf_flux > 0) & np.isfinite(T.psf_flux_err) & (T.psf_flux_err > 0)]
            out = pd.DataFrame({'ra': T.ra.values, 'dec': T.dec.values,
                                'm': (ZP - 2.5 * np.log10(T.psf_flux.values)).astype('f4'),
                                'e': (1.0857 * T.psf_flux_err.values / T.psf_flux.values).astype('f4'),
                                'fl': T.psf_flags.values.astype('i4')})
            out.to_parquet(p + '.tmp', index=False); os.replace(p + '.tmp', p)
            return True
        except FileNotFoundError:
            return False
        except Exception as e:
            print('  retry', fset, type(e).__name__, str(e)[:60], flush=True); time.sleep(3 * (k + 1))
    return False


def slim_all(plans=(3, 4, 5)):
    from concurrent.futures import ThreadPoolExecutor
    t0 = time.time()
    for p in plans:
        a = fp(p)[0]
        with ThreadPoolExecutor(16) as ex:
            ok = list(ex.map(slim, a.fileSetName))
        print(f'plan {p}: {sum(ok)}/{len(ok)} catalogs, {time.time() - t0:.0f}s', flush=True)


def load(fset):
    p = f'{SL}/{fset}.parquet'
    return pd.read_parquet(p) if os.path.exists(p) else None


def tan(ra, dec, ra0, dec0):
    ra, dec, ra0, dec0 = map(np.radians, (ra, dec, ra0, dec0))
    c = np.sin(dec0) * np.sin(dec) + np.cos(dec0) * np.cos(dec) * np.cos(ra - ra0)
    x = np.cos(dec) * np.sin(ra - ra0) / c
    y = (np.cos(dec0) * np.sin(dec) - np.sin(dec0) * np.cos(dec) * np.cos(ra - ra0)) / c
    return np.degrees(x) * 3600, np.degrees(y) * 3600


def local_corr(x, y, m, d, ok, k=80):
    """Median of d over the k nearest well-measured stars of similar magnitude."""
    corr = np.full(len(d), np.nan)
    bins = np.floor(m)
    for b in np.unique(bins[np.isfinite(d)]):
        sel = (bins == b) & np.isfinite(d)
        ref = ok & (np.abs(m - (b + 0.5)) < 1.0)
        if ref.sum() < 30: ref = ok
        if ref.sum() < 30: continue
        kk = min(k, int(ref.sum()))
        _, ii = cKDTree(np.c_[x[ref], y[ref]]).query(np.c_[x[sel], y[sel]], k=kk)
        corr[sel] = np.median(d[ref][ii], axis=1)
    return corr


def robust_sigma(m, v, use):
    """Robust scatter of v as a function of magnitude, evaluated at every m."""
    s = np.full(len(m), np.nan)
    edges = np.arange(10, 25, MBIN)
    cen, sig = [], []
    for lo in edges:
        b = use & (m >= lo) & (m < lo + MBIN) & np.isfinite(v)
        if b.sum() >= 40:
            cen.append(lo + MBIN / 2); sig.append(1.4826 * np.median(np.abs(v[b] - np.median(v[b]))))
    if len(cen) < 2: return s
    return np.interp(m, cen, sig)


def full_inside(path, ra, dec, r_as):
    """True where a circle of radius r_as (arcsec) around each point lies inside the polygon."""
    r = r_as / 3600.0; c = np.cos(np.radians(dec))
    ok = np.ones(len(ra), bool)
    for dx, dy in ((r / c, 0), (-r / c, 0), (0, r), (0, -r)):
        ok &= path.contains_points(np.c_[ra + dx, dec + dy])
    return ok


def agg(tree, f, xy, r):
    """Total flux of catalog sources within r of each position (deblending-proof)."""
    L = tree.query_ball_point(xy, r)
    return np.array([f[l].sum() if l else 0.0 for l in L])


def anchor(i5, filt):
    a5, P5, PA5 = fp(5); a3, P3, PA3 = fp(3)
    fs5 = a5.fileSetName[i5]
    of = f'{TO}/{filt}_{i5:05d}.parquet'
    if os.path.exists(of): return 'done'
    A = load(fs5)
    if A is None: return 'nocat'
    path5 = PA5[i5]
    cand = [j for j in a3.index[a3.optical_element == filt] if PA3[j].intersects_path(path5)]
    ra0, dec0 = P5[i5][:, 0].mean(), P5[i5][:, 1].mean()
    xA, yA = tan(A.ra.values, A.dec.values, ra0, dec0)
    mA, eA, flA = A.m.values.astype('f8'), A.e.values.astype('f8'), A.fl.values
    fA = 10 ** (-0.4 * (mA - ZP))
    xy = np.c_[xA, yA]
    in5 = full_inside(path5, A.ra.values, A.dec.values, RAGG + 0.3)
    F5 = agg(cKDTree(xy), fA, xy, RAGG)
    n, J = len(A), len(cand)
    D = np.full((n, J), np.nan); DI = np.full((n, J), np.nan); FL = flA.copy()
    cover = np.zeros(n, 'i2')
    for c, j in enumerate(cand):
        B = load(a3.fileSetName[j])
        if B is None: continue
        cov = in5 & full_inside(PA3[j], A.ra.values, A.dec.values, RAGG + 0.3)
        if not cov.any(): continue
        cover += cov
        xB, yB = tan(B.ra.values, B.dec.values, ra0, dec0)
        k = (xB > xA.min() - 3) & (xB < xA.max() + 3) & (yB > yA.min() - 3) & (yB < yA.max() + 3)
        xB, yB, mB, flB = xB[k], yB[k], B.m.values[k].astype('f8'), B.fl.values[k]
        if len(xB) < 50: continue
        tB = cKDTree(np.c_[xB, yB])
        F3 = agg(tB, 10 ** (-0.4 * (mB - ZP)), xy, RAGG)
        F3 = np.maximum(F3, 10 ** (-0.4 * (FAINT - ZP)))
        D[cov, c] = -2.5 * np.log10(F5[cov] / F3[cov])
        dd, ii = tB.query(xy, distance_upper_bound=MATCH)
        hit = (dd < MATCH) & cov
        DI[hit, c] = mA[hit] - mB[ii[hit]]
        D[cov & ~hit, c] = np.nan     # star not in this catalog: crowding incompleteness, not a measurement
        FL[hit] |= flB[ii[hit]]
        ok = hit & (flA == 0) & (mA > 13.5) & (mA < 20.5) & (eA < 0.05) & np.isfinite(D[:, c])
        corr = local_corr(xA, yA, mA, D[:, c], ok)
        D[:, c] -= corr
        DI[:, c] -= corr
    n3 = np.isfinite(D).sum(1)
    with np.errstate(all='ignore'):
        dm = np.nanmean(D, 1); sp = np.nanstd(D, 1); dmi = np.nanmean(DI, 1)
    good = (n3 >= 2) & (flA == 0) & (eA < 0.1)
    sig = robust_sigma(mA, dm, good)
    pair = np.full(n, np.nan)
    two = n3 >= 2
    if two.any():
        o = np.argsort(~np.isfinite(D), axis=1, kind='stable')[:, :2]
        v = D[np.arange(n)[:, None], o]
        pair[two] = (v[two, 0] - v[two, 1]) / np.sqrt(2)
    sig1 = robust_sigma(mA, pair, good)
    with np.errstate(all='ignore'):
        z = dm / sig
        zs = sp * np.sqrt(n3 / np.maximum(n3 - 1, 1)) / sig1
        mag_agg = ZP - 2.5 * np.log10(F5)
    T = pd.DataFrame({'ra': A.ra.values, 'dec': A.dec.values, 'm5': mA.astype('f4'), 'e5': eA.astype('f4'),
                      'magg5': mag_agg.astype('f4'), 'n3': n3.astype('i1'), 'fl': FL,
                      'dm': dm.astype('f4'), 'dmi': dmi.astype('f4'), 'sig': sig.astype('f4'),
                      'z': z.astype('f4'), 'zs': zs.astype('f4')})
    T = T[T.n3 > 0]
    T.to_parquet(of + '.tmp', index=False); os.replace(of + '.tmp', of)
    return f'{len(T)} stars, {J} plan-3 exposures'


def _job(args):
    i5, filt = args
    try:
        return i5, filt, anchor(i5, filt)
    except Exception as e:
        return i5, filt, f'ERR {type(e).__name__} {str(e)[:80]}'


def run_all(filts=FILTS, limit=None, procs=2):
    from concurrent.futures import ProcessPoolExecutor
    a5 = fp(5)[0]; fp(3)
    jobs = [(i, f) for f in filts for i in a5.index[a5.optical_element == f]]
    if limit: jobs = jobs[:limit]
    t0 = time.time()
    import multiprocessing as mp
    with ProcessPoolExecutor(procs, mp_context=mp.get_context('fork')) as ex:
        for k, (i, f, r) in enumerate(ex.map(_job, jobs, chunksize=2)):
            if k % 25 == 0 or r.startswith('ERR'):
                print(f'{k + 1}/{len(jobs)} {f} {i}: {r}  {time.time() - t0:.0f}s', flush=True)
    print('run_all done', round(time.time() - t0), 's', flush=True)


KEEP = ['ra', 'dec', 'm5', 'e5', 'magg5', 'n3', 'fl', 'dm', 'dmi', 'sig', 'z', 'zs']
COLS_OUT = ('m5', 'e5', 'magg5', 'n3', 'fl', 'dm', 'dmi', 'sig', 'z', 'zs', 'cons')


def _rd(p):
    X = pd.read_parquet(p, columns=KEEP)
    X['cons'] = (np.abs(X.dm - X.dmi) < 3 * X.sig).astype('i1')
    return X


def _xy(ra, dec):
    d0 = np.radians(-29.0)
    return np.c_[np.asarray(ra) * np.cos(d0) * 3600, np.asarray(dec) * 3600]


def combine(zmin=5.0, ev_csv=f'{W}/lc/known_events_2026_footprint.csv'):
    """Streaming (low memory). Seeds = |z| >= zmin, >= 2 plan 3 exposures, no flags, single-source and
    total-light changes agree, in any filter; plus every known microlensing event position. For each
    seed, the best measurement (most plan 3 exposures) in each filter is collected."""
    t0 = time.time()
    seeds, nstar, samp = [], {}, []
    for f in FILTS:
        fs = sorted(glob.glob(f'{TO}/{f}_*.parquet')); n = 0
        for p in fs:
            X = _rd(p); n += len(X)
            k = (X.z.abs() >= zmin) & (X.n3 >= 2) & (X.fl == 0) & (X.cons == 1)
            seeds.append(X.loc[k, ['ra', 'dec']].assign(src=f))
            samp.append(X.sample(frac=0.02, random_state=1).assign(filt=f))
        nstar[f] = n
        print(f, n, 'star rows (overlaps counted twice);', sum(len(x) for x in seeds if len(x) and x.src.iloc[0] == f), 'seeds', round(time.time() - t0), 's', flush=True)
    pd.concat(samp, ignore_index=True).to_parquet(f'{OUT}/lc_sample.parquet', index=False)
    S = pd.concat(seeds, ignore_index=True)
    if os.path.exists(ev_csv):
        E = pd.read_csv(ev_csv)
        S = pd.concat([S, pd.DataFrame({'ra': E.ra, 'dec': E.dec, 'src': 'event:' + E.ev})], ignore_index=True)
    sxy = _xy(S.ra, S.dec)
    pr = cKDTree(sxy).query_pairs(0.15, output_type='ndarray')
    ev = S.src.str.startswith('event:').values
    drop = np.zeros(len(S), bool)
    for i, j in pr:
        if ev[i] or ev[j]: continue          # keep event positions exactly
        drop[max(i, j)] = True
    S = S[~drop].reset_index(drop=True); sxy = sxy[~drop]
    st = cKDTree(sxy)
    print('seeds after merge', len(S), flush=True)
    C = S.copy()
    for f in FILTS:
        best_n = np.full(len(S), -1); vals = {c: np.full(len(S), np.nan) for c in COLS_OUT}; sep = np.full(len(S), np.nan)
        for p in sorted(glob.glob(f'{TO}/{f}_*.parquet')):
            X = _rd(p)
            r = 0.15
            d, i = st.query(_xy(X.ra, X.dec), distance_upper_bound=0.4)
            # events: nearest star within 0.4"; others: within 0.15"
            okm = np.isfinite(d) & ((d < r) | ev_sel(S, i))
            for q in np.where(okm)[0]:
                si = i[q]
                if X.n3.values[q] > best_n[si] or (X.n3.values[q] == best_n[si] and d[q] < sep[si]):
                    best_n[si] = X.n3.values[q]; sep[si] = d[q]
                    for c in COLS_OUT: vals[c][si] = X[c].values[q]
        for c in COLS_OUT: C[f'{c}_{f}'] = vals[c]
        C[f'sep_{f}'] = sep
        print(f, 'collected', round(time.time() - t0), 's', flush=True)
    C.to_parquet(f'{OUT}/lc_flagged.parquet', index=False)
    json.dump(nstar, open(f'{OUT}/lc_counts.json', 'w'))
    print('flagged rows:', len(C), round(time.time() - t0), 's', flush=True)
    return C


def ev_sel(S, i):
    """True where the matched seed index i is a known-event position."""
    isev = S.src.str.startswith('event:').values
    out = np.zeros(len(i), bool); ok = i < len(S)
    out[ok] = isev[i[ok]]
    return out
