"""Image-level vetting of microlensing candidates (helpers of 19_lightcurves.py as module L).
Run: python analysis/22_ml_vet.py   Output: $ROMAN_GC_WORK/lc/ml_vet_phot.csv

For each target, every exposure of plans 3-5 that fully covers it: forced aperture photometry
(r = 2 px, sky annulus 6-10 px) on the cal image at the fixed sky position, calibrated per exposure
against up to 60 nearby comparison stars of similar brightness measured the same way. Output per
exposure: change in magnitude relative to the median of plan 3 in the same filter, the scatter of
the comparison stars (empirical error), and the comparisons' own changes. Two known 2026 KMTNet
events serve as controls.
"""
import io, os, time
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from rpaths import W, load
from concurrent.futures import ThreadPoolExecutor
import roman_datamodels as rdm
L = load('19_lightcurves.py')

TARGETS = {
    'cand2': (265.60401, -28.25924), 'cand3': (267.65977, -30.27733), 'cand5': (268.68558, -29.54384),
    'KMT-1867': (267.530375, -30.806139), 'KMT-2105': (268.163667, -30.248661),
}
R_AP, R_IN, R_OUT = 2.0, 6.0, 10.0
NCOMP, COMP_R, COMP_DM = 150, 60.0, 1.5


def _gold():
    if not os.path.exists(f'{W}/lc/ml_gold.csv'): return      # the rounded positions above are recentered in comps()
    g = pd.read_csv(f'{W}/lc/ml_gold.csv')
    for k, (ra, dec) in list(TARGETS.items()):
        if k.startswith('cand'):
            i = int(np.argmin(np.hypot(g.ra - ra, g.dec - dec))); TARGETS[k] = (g.ra[i], g.dec[i])


def phot(d, x, y, dq=None):
    """Aperture flux at float pixel positions (arrays), 5x5 subpixel sampling, median sky annulus."""
    out = np.full(len(x), np.nan)
    H = int(R_OUT) + 2
    yy, xx = np.mgrid[-H:H + 1, -H:H + 1]
    sub = (np.arange(5) - 2) / 5.0
    for n, (x0, y0) in enumerate(zip(x, y)):
        if not (np.isfinite(x0) and np.isfinite(y0)): continue
        ix, iy = int(round(x0)), int(round(y0))
        if ix - H < 0 or iy - H < 0 or ix + H >= d.shape[1] or iy + H >= d.shape[0]: continue
        c = np.array(d[iy - H:iy + H + 1, ix - H:ix + H + 1], float)
        if dq is not None: c[(dq[iy - H:iy + H + 1, ix - H:ix + H + 1] & 1) > 0] = np.nan   # DO_NOT_USE
        dx, dy = xx + ix - x0, yy + iy - y0
        r = np.hypot(dx, dy)
        sky = c[(r >= R_IN) & (r <= R_OUT)]; sky = sky[np.isfinite(sky)]
        if len(sky) < 20: continue
        s = np.median(sky)
        w = np.zeros_like(c, float)
        for a in sub:
            for b in sub:
                w += np.hypot(dx + a, dy + b) <= R_AP
        w /= 25.0
        cc = c[w > 0]
        if not np.all(np.isfinite(cc)): continue
        out[n] = np.sum((c - s)[w > 0] * w[w > 0])
    return out


def exposures(ra, dec):
    rows = []
    for p in (3, 4, 5):
        a, P, PA = L.fp(p)
        for j in range(len(a)):
            if L.full_inside(PA[j], np.array([ra]), np.array([dec]), 3.0)[0]:
                rows.append((p, j, a.fileSetName[j], a.optical_element[j], a.t[j]))
    return rows


def comps(fs, ra, dec):
    L.slim(fs); B = L.load(fs)
    dx, dy = L.tan(B.ra.values, B.dec.values, ra, dec); r = np.hypot(dx, dy)
    k = int(np.argmin(r)); m0 = B.m.values[k] if r[k] < 0.5 else np.nan
    if r[k] < 0.5: ra, dec = B.ra.values[k], B.dec.values[k]      # recenter on the catalog star
    if not np.isfinite(m0): m0 = np.nanmedian(B.m.values[r < 2]) if (r < 2).any() else 18.0
    sel = (r > 3) & (r < COMP_R) & (B.fl.values == 0) & (np.abs(B.m.values - m0) < COMP_DM)
    # isolated: no brighter catalog source within 1"
    idx = np.where(sel)[0]
    xy = np.c_[dx, dy]; T = cKDTree(xy)
    keep = [i for i in idx if all(B.m.values[j] > B.m.values[i] + 1 for j in T.query_ball_point(xy[i], 1.0) if j != i)]
    keep = sorted(keep, key=lambda i: r[i])[:NCOMP]
    return B.ra.values[keep], B.dec.values[keep], m0, ra, dec


def measure_one(args):
    fs, ra_all, dec_all = args
    for k in range(3):
        try:
            with rdm.open(io.BytesIO(L._fs().cat(f'stpubdata/roman/public/1054/L2/{fs}_cal.asdf'))) as dm:
                x, y = dm.meta.wcs.invert(ra_all, dec_all)
                return phot(np.asarray(dm.data), np.atleast_1d(x), np.atleast_1d(y), np.asarray(dm.dq))
        except Exception as e:
            print('  retry', fs, type(e).__name__, str(e)[:80], flush=True); time.sleep(3)
    return np.full(len(ra_all), np.nan)


def vet(name, ra, dec):
    """One comparison set (from the first plan 3 F213 catalog) measured in every covering exposure."""
    E = pd.DataFrame(exposures(ra, dec), columns=['plan', 'j', 'fs', 'filt', 't'])
    ref = E[(E.plan == 3) & (E.filt == 'F213')].iloc[0]
    cra, cdec, m0, ra, dec = comps(ref.fs, ra, dec)
    RA = np.r_[ra, cra]; DE = np.r_[dec, cdec]
    with ThreadPoolExecutor(3) as ex:
        F = np.vstack(list(ex.map(measure_one, [(fs, RA, DE) for fs in E.fs])))   # (nexp, 1+ncomp)
    with np.errstate(all='ignore'):
        M = -2.5 * np.log10(F)
    out = []
    # (a) same filter, plans 3 and 5: change relative to plan 3, zero point from the comparisons
    base3 = {}
    for f in E.filt.unique():
        k = (E.filt == f).values; b = k & (E.plan == 3).values
        if not b.any(): continue
        with np.errstate(all='ignore'):
            base3[f] = np.nanmedian(M[b], 0)
            dM = M[k] - base3[f]
            zp = np.nanmedian(dM[:, 1:], 1); res = dM[:, 1:] - zp[:, None]
            sc = 1.4826 * np.nanmedian(np.abs(res - np.nanmedian(res, 1)[:, None]), 1)
        for g, dm_, e_ in zip(E[k].itertuples(), dM[:, 0] - zp, sc):
            out.append(dict(target=name, plan=g.plan, filt=f, t=g.t, fs=g.fs, method='same_filter', dm=dm_, err=e_))
    # (b) plan 4 filters: predict each star's plan 4 magnitude from its plan 3 magnitudes (comparisons fit)
    X = np.vstack([base3[f] for f in ('F062', 'F184', 'F213') if f in base3]).T     # (1+ncomp, k)
    A = np.c_[np.ones(len(X)), X]
    for g in E[E.plan == 4].itertuples():
        y = M[g.Index]
        ok = np.isfinite(y) & np.all(np.isfinite(X), 1); ok[0] = False
        if ok.sum() < 20 or not np.all(np.isfinite(X[0])): continue
        w = ok.copy()
        for _ in range(3):
            c, *_ = np.linalg.lstsq(A[w], y[w], rcond=None)
            r = y - A @ c; s = 1.4826 * np.nanmedian(np.abs(r[ok] - np.nanmedian(r[ok])))
            w = ok & (np.abs(r) < 4 * s)
        out.append(dict(target=name, plan=4, filt=g.filt, t=g.t, fs=g.fs, method='color_pred', dm=r[0], err=s))
    print(f'{name}: {len(E)} exposures, {len(cra)} comparisons, F213~{m0:.2f}', flush=True)
    return pd.DataFrame(out)


def run():
    _gold()
    R = pd.concat([vet(k, *v) for k, v in TARGETS.items()], ignore_index=True)
    R.to_csv(f'{W}/lc/ml_vet_phot.csv', index=False)
    return R


if __name__ == '__main__': run()
