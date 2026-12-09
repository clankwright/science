# Own jump (cosmic-ray) detection on L1 ramps, since public L2 files carry no jump flags.
# IM_60_5 read pattern: resultants = mean of frames [1], [2], [14..18], [19]; frame 3.16 s.
# Three intervals between resultants (about 3.2 s, 44 s, 9.5 s). Cosmic rays only add charge, so a
# jump shows as one interval's rate far above the rate from the other intervals.
import sys, time
sys.path.insert(0, '/home/jovyan/work/roman_gc')
import numpy as np, pandas as pd, fsspec, roman_datamodels as rdm
from scipy import ndimage
import known_asteroids as ka

GAIN = 1.8          # e-/DN, assumed (only scales the photon-noise term)
REF = 4             # reference-pixel border: uncal pixel = cal pixel + 4
SAT_DN = 55000      # treat brighter raw values as saturated / nonlinear


def open_uncal(fs):
    """Whole-file download (presigned links expire in seconds), then open from memory."""
    import tracklets_v2 as tk
    b = tk.fetch(fs + '_uncal.asdf')
    return rdm.open(b) if b is not None else None


def jumps(dm, nsig=6.0):
    """Return dict with per-pixel jump significance, the interval of the jump (0, 1, 2; -1 none),
    the jump size in DN, and the read noise estimate."""
    D = np.asarray(dm.data, dtype=np.float32)                    # (4, 4096, 4096)
    rp = dm.meta.exposure.read_pattern; tf = float(dm.meta.exposure.frame_time)
    n = np.array([len(r) for r in rp], float); t = np.array([np.mean(r) for r in rp]) * tf
    dt = np.diff(t)                                               # 3 intervals
    d = np.diff(D, axis=0)                                        # DN per interval
    # read noise from the first difference of faint pixels: var(d0) = rn^2 (1/n0 + 1/n1) + sky
    faint = d[1] / dt[1] < np.nanpercentile(d[1] / dt[1], 30)
    s0 = 1.4826 * np.median(np.abs(d[0][faint] - np.median(d[0][faint])))
    rn = s0 / np.sqrt(1 / n[0] + 1 / n[1])
    sig = np.zeros(D.shape[1:], np.float32); which = np.full(D.shape[1:], -1, np.int8); size = np.zeros(D.shape[1:], np.float32)
    for k in range(3):
        others = [j for j in range(3) if j != k]
        # rate from the other two intervals, weighted by their duration
        r_o = (d[others[0]] + d[others[1]]) / (dt[others[0]] + dt[others[1]])
        r_o = np.clip(r_o, 0, None)
        excess = d[k] - r_o * dt[k]                               # DN beyond expectation
        var = rn ** 2 * (1 / n[k] + 1 / n[k + 1]) + r_o * dt[k] / GAIN \
            + (dt[k] / (dt[others[0]] + dt[others[1]])) ** 2 * (2 * rn ** 2 + r_o * (dt[others[0]] + dt[others[1]]) / GAIN)
        z = excess / np.sqrt(var)
        better = z > sig
        sig[better] = z[better]; which[better] = k; size[better] = excess[better]
    flag = (sig > nsig) & (D.max(axis=0) < SAT_DN)
    which[~flag] = -1
    return dict(sig=sig, which=which, size=size, flag=flag, rn=rn, dt=dt)


def summarize(J):
    lab, nc = ndimage.label(J['flag'])
    return dict(rn_DN=round(float(J['rn']), 2), flagged_frac=round(float(J['flag'].mean()), 5), clusters=int(nc),
                per_interval=[int(((J['which'] == k)).sum()) for k in range(3)])


def at(J, x_cal, y_cal, r=2):
    """Jump flags within r pixels of a cal-image position: count, intervals present, max significance."""
    x, y = int(round(x_cal)) + REF, int(round(y_cal)) + REF
    w = J['which'][y - r:y + r + 1, x - r:x + r + 1]; s = J['sig'][y - r:y + r + 1, x - r:x + r + 1]
    f = w >= 0
    return dict(njump=int(f.sum()), intervals=sorted(set(w[f].tolist())), maxsig=round(float(s.max()), 1),
                size_DN=round(float(J['size'][y - r:y + r + 1, x - r:x + r + 1][f].sum()), 0) if f.any() else 0.0)


class _Cut:
    """Minimal stand-in for a model holding only a patch of the ramp, for jumps()."""
    def __init__(self, data, meta):
        self.data = data; self.meta = meta


def jumps_at(dm, x_cal, y_cal, r=2, pad=12, rn=6.3, nsig=6.0):
    """Jump check in a small patch around a cal-image position (uses a fixed read noise)."""
    x, y = int(round(x_cal)) + REF, int(round(y_cal)) + REF
    if not (pad <= x < 4096 - pad and pad <= y < 4096 - pad): return dict(njump=-1, intervals=[], maxsig=np.nan, size_DN=np.nan)
    D = np.asarray(dm.data[:, y - pad:y + pad + 1, x - pad:x + pad + 1], dtype=np.float32)
    rp = dm.meta.exposure.read_pattern; tf = float(dm.meta.exposure.frame_time)
    n = np.array([len(q) for q in rp], float); t = np.array([np.mean(q) for q in rp]) * tf; dt = np.diff(t)
    d = np.diff(D, axis=0)
    sig = np.zeros(D.shape[1:], np.float32); which = np.full(D.shape[1:], -1, np.int8); size = np.zeros(D.shape[1:], np.float32)
    for k in range(3):
        o = [j for j in range(3) if j != k]; T = dt[o[0]] + dt[o[1]]
        r_o = np.clip((d[o[0]] + d[o[1]]) / T, 0, None)
        excess = d[k] - r_o * dt[k]
        var = rn ** 2 * (1 / n[k] + 1 / n[k + 1]) + r_o * dt[k] / GAIN + (dt[k] / T) ** 2 * (2 * rn ** 2 + r_o * T / GAIN)
        z = excess / np.sqrt(var); b = z > sig
        sig[b] = z[b]; which[b] = k; size[b] = excess[b]
    flag = (sig > nsig) & (D.max(axis=0) < SAT_DN); which[~flag] = -1
    c = slice(pad - r, pad + r + 1)
    w, s, z = which[c, c], sig[c, c], size[c, c]; f = w >= 0
    return dict(njump=int(f.sum()), intervals=sorted(set(w[f].tolist())), maxsig=round(float(s.max()), 1),
                size_DN=round(float(z[f].sum()), 0) if f.any() else 0.0)


def jump_check(P, calimg):
    """For each tracklet: jumps at p1 in exposure A and at p2 in exposure B.
    cr_like = the jumps at a detection all fall in a single readout interval (an instant hit)."""
    U = {}
    def un(fs):
        if fs not in U:
            if len(U) > 8: U.clear()
            U[fs] = open_uncal(fs)
        return U[fs]
    P = P.sort_values(['f1', 'f2']).copy()
    for ix, r in P.iterrows():
        res = []
        for fs, ra, dec in ((r.f1, r.ra1, r.dec1), (r.f2, r.ra2, r.dec2)):
            try:
                dm, C = un(fs), calimg(fs)
                if dm is None or C is None: res.append(None); continue
                x, y = [float(v) for v in C.meta.wcs.invert(ra, dec)]
                res.append(jumps_at(dm, x, y) if np.isfinite(x) and np.isfinite(y) else None)
            except Exception as e:
                print('  jump check failed', fs, type(e).__name__, str(e)[:60], flush=True); res.append(None)
        for k, J in enumerate(res, 1):
            P.loc[ix, f'jump_int{k}'] = ','.join(map(str, J['intervals'])) if J else 'na'
            P.loc[ix, f'jump_sig{k}'] = J['maxsig'] if J else np.nan
        P.loc[ix, 'cr_like'] = any(J is not None and len(J['intervals']) == 1 for J in res)
    return P


def _jump_worker(fs, rows):
    import tracklets_v2 as tk
    try:
        dm = open_uncal(fs); C = tk.calimg(fs, cache={})
    except Exception as e:
        print('  jump image failed', fs, type(e).__name__, flush=True); dm = C = None
    res = []
    for r in rows.itertuples():
        J = None
        if dm is not None and C is not None:
            try:
                x, y = [float(v) for v in C.meta.wcs.invert(r.ra, r.dec)]
                if np.isfinite(x) and np.isfinite(y): J = jumps_at(dm, x, y)
            except Exception as e:
                print('  jump check failed', fs, type(e).__name__, flush=True)
        res.append(dict(key=r.key, J=J))
    return res


def jump_check_fast(P, threads=3):
    """Same result as jump_check(), grouped by exposure (each raw file downloaded once)."""
    import tracklets_v2 as tk
    T = pd.DataFrame([dict(key=(ix, 1), fs=r.f1, ra=r.ra1, dec=r.dec1) for ix, r in P.iterrows()] +
                     [dict(key=(ix, 2), fs=r.f2, ra=r.ra2, dec=r.dec2) for ix, r in P.iterrows()])
    R = tk._by_image(T, _jump_worker, threads=threads, label='jumps')
    J = dict(zip(R.key, R.J))
    P = P.copy()
    for ix in P.index:
        res = [J.get((ix, 1)), J.get((ix, 2))]
        for k, j in enumerate(res, 1):
            P.loc[ix, f'jump_int{k}'] = ','.join(map(str, j['intervals'])) if j else 'na'
            P.loc[ix, f'jump_sig{k}'] = j['maxsig'] if j else np.nan
        P.loc[ix, 'cr_like'] = any(j is not None and len(j['intervals']) == 1 for j in res)
    return P


def cr_rule(P, ratio_max=3.0):
    """Cosmic-ray classification from the jump columns (tuned on plan 3 F062: flags 1% of known
    asteroids, 6% of third-exposure-confirmed unknowns, 81% of unconfirmed unknowns).
    CR-like = jumps at both detections fall in a single readout interval (or none at one), AND
    either the two intervals differ or the jump is too strong for the source flux."""
    i1, i2 = P.jump_int1.astype(str).replace('nan', ''), P.jump_int2.astype(str).replace('nan', '')
    single = (i1.str.len().eq(1) & i2.str.len().le(1)) | (i2.str.len().eq(1) & i1.str.len().le(1))
    smax = P[['jump_sig1', 'jump_sig2']].max(axis=1)
    ratio = smax / np.sqrt(P.fA1.clip(lower=1))
    return single & ((i1 != i2) | (ratio > ratio_max))
