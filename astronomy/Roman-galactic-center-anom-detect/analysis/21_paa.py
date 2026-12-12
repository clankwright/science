# Paschen-alpha (1.875 um) emission-line stars from catalog colors.
# F184 contains Pa-alpha; F158 and F213 are continuum on either side. Ordinary stars, reddened by
# varying amounts of dust, follow a tight relation between (F184 - F213) and (F158 - F213); an
# emission-line star sits above it (too bright in F184). For every plan 5 F184 detector catalog
# ("anchor"), each star's total light within 0.5" is measured in every covering exposure:
#   F184: plan 5 (anchor) and plan 3;  F213: plan 3 and plan 5;  F158: plan 4.
# The star must be matched (0.1") in each catalog used. Per anchor, a robust quadratic fit
#   (F184 - F213) = poly2(F158 - F213)
# gives the excess e = observed - fit (negative = F184 excess = emission). e3 / e5 repeat it with
# plan 3 / plan 5 F184 and F213 only: a real emitter shows the excess on both dates.
# Run on the Nexus: exec(open('21_paa.py').read()); run_all(); collect()
import sys, os, time, glob, types
import numpy as np, pandas as pd
from scipy.spatial import cKDTree

W = '/home/jovyan/work/roman_gc'
L = types.ModuleType('L'); exec(open(f'{W}/_19.py').read(), L.__dict__)
PO = f'{W}/paa_out'; os.makedirs(PO, exist_ok=True)
DONG = f'{W}/lc/dong2011_paa.csv'


def fmags(plan, filt, ra, dec, xy, frame, path_anchor):
    """Two (n_star, n_exp) arrays: total-light magnitudes within RAGG, and the matched source's own
    magnitude, in every covering exposure of plan/filt; NaN where not fully covered or not matched."""
    a, P, PA = L.fp(plan)
    ra0, dec0 = frame
    js = [j for j in a.index[a.optical_element == filt] if PA[j].intersects_path(path_anchor)]
    cols, cols1 = [], []
    for j in js:
        B = L.load(a.fileSetName[j])
        if B is None: continue
        cov = L.full_inside(PA[j], ra, dec, L.RAGG + 0.3)
        if not cov.any(): continue
        xB, yB = L.tan(B.ra.values, B.dec.values, ra0, dec0)
        k = (xB > xy[:, 0].min() - 3) & (xB < xy[:, 0].max() + 3) & (yB > xy[:, 1].min() - 3) & (yB < xy[:, 1].max() + 3)
        if k.sum() < 50: continue
        tB = cKDTree(np.c_[xB[k], yB[k]])
        F = L.agg(tB, 10 ** (-0.4 * (B.m.values[k].astype('f8') - L.ZP)), xy, L.RAGG)
        dd, ii = tB.query(xy, distance_upper_bound=L.MATCH)
        ok = cov & (dd < L.MATCH) & (F > 0)
        m = np.full(len(ra), np.nan); m1 = np.full(len(ra), np.nan)
        with np.errstate(all='ignore'):
            m[ok] = L.ZP - 2.5 * np.log10(F[ok])
        m1[ok] = B.m.values[k][ii[ok]]
        cols.append(m); cols1.append(m1)
    if not cols:
        z = np.full((len(ra), 0), np.nan); return z, z
    return np.vstack(cols).T, np.vstack(cols1).T


def fit_excess(x, y, use):
    """Robust quadratic y = poly2(x); returns residual y - fit for all."""
    ok = use & np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 100: return np.full(len(x), np.nan)
    for _ in range(5):
        c = np.polyfit(x[ok], y[ok], 2)
        r = y - np.polyval(c, x)
        s = 1.4826 * np.median(np.abs(r[ok] - np.median(r[ok])))
        ok &= np.abs(r) < 4 * s
    return y - np.polyval(c, x)


def anchor(i5, dong=None):
    of = f'{PO}/{i5:05d}.parquet'
    if os.path.exists(of): return 'done'
    a5, P5, PA5 = L.fp(5)
    A = L.load(a5.fileSetName[i5])
    if A is None: return 'nocat'
    path5 = PA5[i5]
    frame = (P5[i5][:, 0].mean(), P5[i5][:, 1].mean())
    ra, dec = A.ra.values, A.dec.values
    xA, yA = L.tan(ra, dec, *frame); xy = np.c_[xA, yA]
    in5 = L.full_inside(path5, ra, dec, L.RAGG + 0.3)
    with np.errstate(all='ignore'):
        m184_5 = np.where(in5, L.ZP - 2.5 * np.log10(L.agg(cKDTree(xy), 10 ** (-0.4 * (A.m.values.astype('f8') - L.ZP)), xy, L.RAGG)), np.nan)
    M, M1 = {}, {}
    for key in (('F184', 3), ('F213', 3), ('F213', 5), ('F158', 4)):
        M[key], M1[key] = fmags(key[1], key[0], ra, dec, xy, frame, path5)
    with np.errstate(all='ignore'):
        med = {k: np.nanmedian(v, 1) if v.shape[1] else np.full(len(ra), np.nan) for k, v in M.items()}
        med1 = {k: np.nanmedian(v, 1) if v.shape[1] else np.full(len(ra), np.nan) for k, v in M1.items()}
        n = {k: np.isfinite(v).sum(1) for k, v in M.items()}
    m158 = med[('F158', 4)]
    m184_3, m213_3, m213_5 = med[('F184', 3)], med[('F213', 3)], med[('F213', 5)]
    m184 = np.nanmean(np.c_[m184_3, m184_5], 1); m213 = np.nanmean(np.c_[m213_3, m213_5], 1)
    use = (A.fl.values == 0) & (A.e.values < 0.03) & (m213 > 12.5) & (m213 < 18.5) & np.isfinite(m184_3) & np.isfinite(m213_5)
    e = fit_excess(m158 - m213, m184 - m213, use)
    e3 = fit_excess(m158 - m213_3, m184_3 - m213_3, use)
    e5 = fit_excess(m158 - m213_5, m184_5 - m213_5, use)
    # same with each star's own catalog magnitude (no neighbors): guards against bright neighbors that
    # are in the F184 catalog but missing (saturated) from F158/F213
    s184 = np.nanmean(np.c_[med1[('F184', 3)], np.where(in5, A.m.values, np.nan)], 1)
    s213 = np.nanmean(np.c_[med1[('F213', 3)], med1[('F213', 5)]], 1)
    es = fit_excess(med1[('F158', 4)] - s213, s184 - s213, use)
    lo_, hi_ = np.nanpercentile((m158 - m213)[use], [0.5, 99.5]) if use.sum() > 100 else (np.nan, np.nan)
    sig = L.robust_sigma(m213, e, use & np.isfinite(e))
    with np.errstate(all='ignore'):
        z = e / sig
    T = pd.DataFrame({'ra': ra, 'dec': dec, 'fl': A.fl.values, 'm158': m158, 'm184': m184, 'm213': m213,
                      'm184_3': m184_3, 'm184_5': m184_5, 'm213_3': m213_3, 'm213_5': m213_5,
                      'n158': n[('F158', 4)], 'n184_3': n[('F184', 3)], 'n213': n[('F213', 3)] + n[('F213', 5)],
                      'e': e, 'e3': e3, 'e5': e5, 'es': es, 'sig': sig, 'z': z,
                      'in_range': ((m158 - m213) >= lo_) & ((m158 - m213) <= hi_)})
    keep = (T.z <= -3) | (np.random.default_rng(i5).random(len(T)) < 0.02)
    if dong is not None and len(dong):
        dx, dy = L.tan(dong.ra.values, dong.dec.values, *frame)
        d, _ = cKDTree(np.c_[dx, dy]).query(xy, distance_upper_bound=0.5)
        keep |= np.isfinite(d)
    T = T[keep & np.isfinite(T.e)]
    T.astype({c: 'f4' for c in T.columns if c not in ('ra', 'dec', 'fl', 'in_range') and not c.startswith('n')}).to_parquet(of + '.tmp', index=False)
    os.replace(of + '.tmp', of)
    return f'{len(T)} kept'


def _job(i5):
    try:
        return i5, anchor(i5, _DONG)
    except Exception as e:
        return i5, f'ERR {type(e).__name__} {str(e)[:80]}'


_DONG = pd.read_csv(DONG) if os.path.exists(DONG) else None


def run_all(limit=None, procs=2):
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp
    a5 = L.fp(5)[0]; L.fp(3); L.fp(4)
    jobs = list(a5.index[a5.optical_element == 'F184'])
    if limit: jobs = jobs[:limit]
    t0 = time.time()
    with ProcessPoolExecutor(procs, mp_context=mp.get_context('fork')) as ex:
        for k, (i, r) in enumerate(ex.map(_job, jobs, chunksize=2)):
            if k % 25 == 0 or r.startswith('ERR'):
                print(f'{k + 1}/{len(jobs)} {i}: {r}  {time.time() - t0:.0f}s', flush=True)
    print('run_all done', round(time.time() - t0), 's', flush=True)


def collect():
    X = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(f'{PO}/*.parquet'))], ignore_index=True)
    X.to_parquet(f'{W}/lc/paa_all.parquet', index=False)
    return X
