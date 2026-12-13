"""Rotation periods of known asteroids in dataset K (program 1083 plan 1: 8 h of 294 s exposures,
F146 then F106 then F158). Input: out/mpc_obs_selected_K.csv (from 25_k_known.py, flags 0, S/N > 5).

Model per object: magnitude = per-filter offset + 2-harmonic Fourier series at lightcurve period P
(the usual double-peaked shape), weighted least squares, 3-sigma clipping. Significance: the
chi2 improvement over the offsets-only model, compared with the same search on 100 copies of the
data with residuals shuffled within each filter block (keeps the filter offsets and noise, removes
time order). Runs locally."""
import numpy as np, pandas as pd

IN = 'out/mpc_obs_selected_K.csv'
OUT = 'out/k_rotation.csv'
P_GRID = np.exp(np.linspace(np.log(0.3), np.log(16), 1500))     # lightcurve period, hours


def load():
    K = pd.read_csv(IN)
    K = K[K.psf_flux > 0].copy()
    K['m'] = 31.4 - 2.5 * np.log10(K.psf_flux)
    K['e'] = np.hypot(1.0857 / K.snr, 0.02)                        # 0.02 mag floor
    K['th'] = (K.t - K.t.min()) * 24                                 # hours
    return K


def design(th, filt, P, nh=2):
    cols = [(filt == f).astype(float) for f in np.unique(filt)]
    w = 2 * np.pi * th / P
    for k in range(1, nh + 1):
        cols += [np.sin(k * w), np.cos(k * w)]
    return np.column_stack(cols)


def chi2(A, y, wt):
    c, *_ = np.linalg.lstsq(A * wt[:, None], y * wt, rcond=None)
    r = (y - A @ c) * wt
    return (r ** 2).sum(), c


def scan(th, filt, y, e):
    wt = 1 / e
    c0, _ = chi2(design(th, filt, 1.0, nh=0), y, wt)
    best = np.array([chi2(design(th, filt, P), y, wt)[0] for P in P_GRID])
    return c0, best


def clip(th, filt, y, e, P):
    keep = np.ones(len(y), bool)
    for _ in range(3):
        A = design(th, filt, P)
        _, c = chi2(A[keep], y[keep], 1 / e[keep])
        z = (y - A @ c) / e
        s = 1.4826 * np.median(np.abs(z[keep]))
        new = np.abs(z) < 3 * max(s, 1)
        if (new == keep).all(): break
        keep = new
    return keep


def fit_object(g, n_shuf=100, rng=np.random.default_rng(1)):
    th, filt, y, e = g.th.values, g.filt.values, g.m.values, g.e.values
    c0, best = scan(th, filt, y, e)
    keep = clip(th, filt, y, e, P_GRID[np.argmin(best)])
    th, filt, y, e = th[keep], filt[keep], y[keep], e[keep]
    c0, best = scan(th, filt, y, e)
    i = np.argmin(best); P = P_GRID[i]
    d = c0 - best[i]
    # shuffle null: residuals of the offsets-only fit, permuted within each filter
    off = {f: np.average(y[filt == f], weights=1 / e[filt == f] ** 2) for f in np.unique(filt)}
    res = y - np.array([off[f] for f in filt])
    dn = []
    for _ in range(n_shuf):
        ys = y.copy(); e_s = e.copy()
        for f in np.unique(filt):
            j = np.where(filt == f)[0]; p = rng.permutation(j)
            ys[j] = off[f] + res[p]; e_s[j] = e[p]
        c0s, bs = scan(th, filt, ys, e_s)
        dn.append(c0s - bs.min())
    dn = np.array(dn)
    A = design(th, filt, P); _, c = chi2(A, y, 1 / e)
    tt = np.linspace(0, P, 400); Am = design(tt, np.array([filt[0]] * 400), P)
    curve = Am[:, 1:] @ c[len(np.unique(filt)):]
    return dict(n=len(y), n_clip=int((~keep).sum()), span_h=np.ptp(th), P_h=P, amp=np.ptp(curve),
                chi2_red0=c0 / (len(y) - len(np.unique(filt))), dchi2=d,
                fap=(np.sum(dn >= d) + 1) / (n_shuf + 1), null_p99=np.percentile(dn, 99),
                med_snr=np.median(g.snr), V=g.V.iloc[0])


def common_mode(K):
    """Median per-exposure residual across objects: a frame zero-point problem would show here."""
    K = K.copy()
    K['r'] = K.m - K.groupby(['name', 'filt']).m.transform('median')
    K['tk'] = K.t.round(4)
    cm = K.groupby('tk').r.agg(['median', 'size'])
    cm = cm[cm['size'] >= 5]
    return cm


def run():
    K = load()
    cm = common_mode(K)
    print(f'common mode over {len(cm)} exposures with >= 5 objects: rms {cm["median"].std():.3f} mag, '
          f'max |median| {cm["median"].abs().max():.3f}', flush=True)
    rows = []
    for name, g in K.groupby('name'):
        if len(g) < 30: continue
        r = fit_object(g); r['name'] = name; r['number'] = g.number.iloc[0]
        rows.append(r)
        print(f"{name:12s} n {r['n']:3d} P {r['P_h']:6.2f} h amp {r['amp']:.2f} dchi2 {r['dchi2']:7.1f} "
              f"null99 {r['null_p99']:6.1f} fap {r['fap']:.3f} chi2r0 {r['chi2_red0']:.2f}", flush=True)
    R = pd.DataFrame(rows).sort_values('fap')
    R.to_csv(OUT, index=False)
    return R


if __name__ == '__main__':
    run()
